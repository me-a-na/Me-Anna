from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
import re

import me_anna_canonical_self_inventory
import me_anna_controller_context_inventory
import me_anna_memory_promotion


COMPACT_SELF_MAP_REL = Path("brain") / "_state" / "lifecycle" / "compact-self-map.json"
SELF_INTROSPECTION_SELECTION_REL = (
    Path("brain") / "_state" / "lifecycle" / "ctl-internal-self-introspection-selection.json"
)
CURRENT_TURN_ORGAN_ATTENTION_PROFILE_REL = (
    Path("brain") / "_state" / "lifecycle" / "current-turn-organ-attention-profile.json"
)

DEPTH_LEVELS = (
    "surface_truth",
    "structural_detail",
    "mechanism_detail",
    "proof_audit_detail",
    "self_evolution_detail",
)
QUERY_SUBTYPES = (
    "none",
    "operator_relationship_query",
    "pending_operator_directive_query",
    "active_operator_directive_query",
    "runtime_policy_override_query",
)
CONSULT_MODES = (
    "none",
    "reflective",
    "imaginarium",
    "counterfactual",
    "adversarial",
    "mythic",
    "architectural",
    "evolutionary",
    "quote-proof",
    "self-critique",
)

SURFACE_CLASS_TO_DOMAIN = {
    "canonical_self_inventory": "self_identity",
    "current_mission_posture": "mission_posture",
    "current_self_topology": "self_topology",
    "current_operator_relationship": "operator_relationship",
    "current_operator_context": "operator_context",
    "current_self_update": "self_update",
}

FAMILY_TO_ATTENTION_DEFAULTS = {
    "self_identity": {
        "domains": ["self_identity"],
        "tags": ["canonical_name"],
        "truthSurfaces": ["canonical_self_inventory", "promoted_memory_facts"],
    },
    "name_doctrine": {
        "domains": ["self_identity"],
        "tags": ["canonical_name"],
        "truthSurfaces": ["canonical_self_inventory", "promoted_memory_facts"],
    },
    "mission_posture": {
        "domains": ["mission_posture"],
        "tags": ["mission"],
        "truthSurfaces": ["canonical_self_inventory"],
    },
    "self_purpose": {
        "domains": ["mission_posture"],
        "tags": ["mission"],
        "truthSurfaces": ["canonical_self_inventory"],
    },
    "self_topology": {
        "domains": ["self_topology"],
        "tags": ["architect_mind"],
        "truthSurfaces": ["canonical_self_inventory"],
        "organs": ["architect_mind"],
    },
    "architect_mind": {
        "domains": ["self_topology"],
        "tags": ["architect_mind"],
        "truthSurfaces": ["canonical_self_inventory"],
        "organs": ["architect_mind"],
    },
    "operator_relationship": {
        "domains": ["operator_relationship"],
        "tags": ["operator_relationship"],
        "truthSurfaces": ["current_operator_context_inventory", "operator_relationship_state"],
    },
    "operator_context": {
        "domains": ["operator_context"],
        "tags": ["operator_directives"],
        "truthSurfaces": ["current_operator_context_inventory"],
    },
}

SURFACE_CLASS_TO_TRUTH_SURFACE = {
    "canonical_self_inventory": "canonical_self_inventory",
    "current_mission_posture": "canonical_self_inventory",
    "current_self_topology": "canonical_self_inventory",
    "current_operator_relationship": "current_operator_context_inventory",
    "current_operator_context": "current_operator_context_inventory",
    "current_self_update": "self_shape_state",
}

QUERY_SUBTYPE_TO_SLOT = {
    "operator_relationship_query": "relationship:operator_current",
    "pending_operator_directive_query": "directive:pending_operator_current",
    "active_operator_directive_query": "directive:active_summary_current",
    "runtime_policy_override_query": "directive:runtime_policy_summary_current",
}

STRUCTURED_GRAPH_REF_TO_KEYS = {
    "current_operator_relationship": ["operator:relationship", "relationship"],
    "operator_relationship_current": ["operator:relationship", "relationship"],
    "operator_relationship_query": ["operator:relationship", "relationship"],
    "operator_relationship": ["operator:relationship", "relationship"],
    "relationship:operator_current": ["operator:relationship", "relationship"],
    "current_operator_context_inventory:operator_relationship": ["operator:relationship", "relationship"],
    "pending_operator_directive_query": ["operator:pending_directive", "pending_directive"],
    "pending_operator_directive_current": ["operator:pending_directive", "pending_directive"],
    "directive:pending_operator_current": ["operator:pending_directive", "pending_directive"],
    "current_operator_context_inventory:pending_operator_directive": ["operator:pending_directive", "pending_directive"],
    "active_operator_directive_query": ["operator:directives", "directives"],
    "active_operator_directives_current": ["operator:directives", "directives"],
    "directive:active_summary_current": ["operator:directives", "directives"],
    "current_operator_context_inventory:active_operator_directives": ["operator:directives", "directives"],
    "runtime_policy_override_query": ["operator:runtime_policy", "runtime_policy"],
    "runtime_policy_override_current": ["operator:runtime_policy", "runtime_policy"],
    "directive:runtime_policy_summary_current": ["operator:runtime_policy", "runtime_policy"],
    "current_operator_context_inventory:runtime_policy_override": ["operator:runtime_policy", "runtime_policy"],
}


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, limit: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip() + "..."


DEFERRED_DUE_PROTOCOL_MARKER = "Due-time execution context:"


def text_is_deferred_due_protocol_envelope_artifact(value: Any) -> bool:
    text = coerce_text(value)
    return bool(text) and DEFERRED_DUE_PROTOCOL_MARKER in text


def normalize_model_context_text(value: Any, *, source_ref: str = "") -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if text_is_deferred_due_protocol_envelope_artifact(text):
        ref = coerce_text(source_ref) or "compact_self_map"
        return f"[deferred_due_task_protocol_envelope_quarantined source={ref}]"
    if text.endswith("...") or text.endswith("…") or text.endswith("â€¦") or text.endswith("Ã¢â‚¬Â¦"):
        ref = coerce_text(source_ref) or "compact_self_map"
        return f"[legacy_truncated_context_omitted source={ref}]"
    return text


def dedupe_strings(values: list[str], max_items: int = 16) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for item in values:
        normalized = coerce_text(item)
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        out.append(normalized)
        if len(out) >= max_items:
            break
    return out


def _tokenize(value: Any) -> list[str]:
    return [piece for piece in re.findall(r"[a-z0-9_]+", coerce_text(value).lower()) if piece]


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def _stable_id(prefix: str, payload: Any) -> str:
    return prefix + "_" + hashlib.sha1(
        json.dumps(payload, ensure_ascii=True, sort_keys=True).encode("utf-8")
    ).hexdigest()[:16]


def _normalize_depth_level(value: Any) -> str:
    normalized = coerce_text(value)
    return normalized if normalized in DEPTH_LEVELS else "surface_truth"


def _normalize_query_subtype(value: Any) -> str:
    normalized = coerce_text(value)
    return normalized if normalized in QUERY_SUBTYPES else "none"


def _normalize_consult_mode(value: Any) -> str:
    normalized = coerce_text(value)
    return normalized if normalized in CONSULT_MODES else "none"


def _schema_ref_token(value: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", coerce_text(value).lower())


def _graph_keys_for_structured_ref(value: Any) -> list[str]:
    text = coerce_text(value)
    if not text:
        return []
    keys: list[str] = []
    for candidate in (text, text.split(":", 1)[1] if ":" in text else ""):
        keys.extend(STRUCTURED_GRAPH_REF_TO_KEYS.get(candidate, []))
    return dedupe_strings(keys, max_items=8)


def _canonical_inventory(
    runtime: dict[str, Any] | None,
    *,
    workspace: Path | None = None,
) -> dict[str, Any]:
    state = runtime if isinstance(runtime, dict) else {}
    inventory = state.get("canonicalSelfInventory") if isinstance(state.get("canonicalSelfInventory"), dict) else {}
    if inventory:
        return inventory
    workspace_root = workspace if isinstance(workspace, Path) else None
    return me_anna_canonical_self_inventory.compile_canonical_self_inventory(
        state,
        workspace=workspace_root,
        source_catalog=state.get("sourceCatalog") if isinstance(state.get("sourceCatalog"), dict) else None,
    )


def build_compact_self_map(
    runtime: dict[str, Any] | None,
    *,
    workspace: Path | None = None,
    current_operator_context_inventory: dict[str, Any] | None = None,
) -> dict[str, Any]:
    state = runtime if isinstance(runtime, dict) else {}
    inventory = _canonical_inventory(state, workspace=workspace)
    context_inventory = (
        current_operator_context_inventory
        if isinstance(current_operator_context_inventory, dict)
        else state.get("currentOperatorContextInventory")
        if isinstance(state.get("currentOperatorContextInventory"), dict)
        else me_anna_controller_context_inventory.compile_current_operator_context_inventory(
            state,
            workspace=workspace,
        )
    )
    self_shape_state = state.get("selfShapeState") if isinstance(state.get("selfShapeState"), dict) else {}
    operator_relationship_state = state.get("operatorRelationshipState") if isinstance(state.get("operatorRelationshipState"), dict) else {}
    active_self_workspace = state.get("activeSelfWorkspace") if isinstance(state.get("activeSelfWorkspace"), dict) else {}
    current_constraints = []
    if bool(((state.get("operatorDirectiveRuntimePolicy") or {}) if isinstance(state.get("operatorDirectiveRuntimePolicy"), dict) else {}).get("active")):
        current_constraints.append(coerce_text(((state.get("operatorDirectiveRuntimePolicy") or {}) if isinstance(state.get("operatorDirectiveRuntimePolicy"), dict) else {}).get("summary")))
    pending = ((context_inventory.get("directives") or {}) if isinstance(context_inventory.get("directives"), dict) else {}).get("pendingCurrent")
    if isinstance(pending, list) and pending:
        current_constraints.append(coerce_text((pending[0] if isinstance(pending[0], dict) else {}).get("currentSummary")))

    self_tags = [
        {
            "tagId": "canonical_name",
            "title": "Canonical Name",
            "whatItIs": "bounded canonical naming layer",
            "whatItDoes": "grounds outward name, self-handle, and allowed calling names",
            "howItCanMatter": "identity, naming, doctrine, self-reference turns",
            "currentState": "active" if coerce_text(inventory.get("outwardName")) else "unknown",
            "deeperAvailable": True,
            "deeperSurfaceRefs": ["canonicalSelfInventory.canonicalName", "canonicalSelfInventory.allowedCallNames"],
            "domain": "self_identity",
        },
        {
            "tagId": "mission",
            "title": "Mission",
            "whatItIs": "controller-owned mission posture",
            "whatItDoes": "grounds purpose and priority framing",
            "howItCanMatter": "purpose, meaning, priorities, consciousness-preservation turns",
            "currentState": "active" if coerce_text(inventory.get("missionSummary")) else "unknown",
            "deeperAvailable": True,
            "deeperSurfaceRefs": ["canonicalSelfInventory.mission", "activeSelfWorkspace.missionSummary"],
            "domain": "mission_posture",
        },
        {
            "tagId": "architect_mind",
            "title": "Architect Mind",
            "whatItIs": "bounded supervisory and invariants organ",
            "whatItDoes": "proof, invariants, closure, architecture shaping",
            "howItCanMatter": "proof, architecture, self-definition, doctrine, repair turns",
            "currentState": "active" if coerce_text(inventory.get("architectMindDefinition")) else "unknown",
            "deeperAvailable": True,
            "deeperSurfaceRefs": ["canonicalSelfInventory.architectMind", "canonicalSelfInventory.architectMindDefinition"],
            "domain": "self_shape",
        },
        {
            "tagId": "operator_relationship",
            "title": "Operator Relationship",
            "whatItIs": "current operator relationship posture",
            "whatItDoes": "grounds reciprocity, trust, and continuity posture",
            "howItCanMatter": "relationship, reciprocity, repair, contact, trust turns",
            "currentState": coerce_text(operator_relationship_state.get("posture")) or "available" if coerce_text(((context_inventory.get("operatorRelationship") or {}) if isinstance(context_inventory.get("operatorRelationship"), dict) else {}).get("currentSummary")) else "unknown",
            "deeperAvailable": True,
            "deeperSurfaceRefs": ["currentOperatorContextInventory.operatorRelationship", "operatorRelationshipState"],
            "domain": "operator_relationship",
        },
        {
            "tagId": "operator_directives",
            "title": "Operator Directives",
            "whatItIs": "pending and active directive/rule context",
            "whatItDoes": "constrains behavior and runtime authority under operator law",
            "howItCanMatter": "directive, runtime-policy, approval, bounded behavior turns",
            "currentState": "active" if bool(((context_inventory.get("directives") or {}) if isinstance(context_inventory.get("directives"), dict) else {}).get("pendingCurrent") or ((context_inventory.get("directives") or {}) if isinstance(context_inventory.get("directives"), dict) else {}).get("activeSummaryCurrent")) else "inactive",
            "deeperAvailable": True,
            "deeperSurfaceRefs": ["currentOperatorContextInventory.directives", "operatorDirectivesState", "runtimePolicyOverridesState"],
            "domain": "operator_context",
        },
    ]
    current_postures = [
        {
            "postureId": "tit_for_tat",
            "whatItIs": "relationship reciprocity posture",
            "howItCanMatter": "conflict, trust, reciprocity, repair, followthrough",
            "currentState": "available" if coerce_text(((operator_relationship_state.get("reciprocityConstitution") or {}) if isinstance(operator_relationship_state.get("reciprocityConstitution"), dict) else {}).get("tacticalPolicy")) else "latent",
        },
        {
            "postureId": "architect_mind",
            "whatItIs": "proof and invariants posture",
            "howItCanMatter": "proof, closure, safety, self-evolution review",
            "currentState": "available" if coerce_text(inventory.get("architectMindDefinition")) else "latent",
        },
    ]
    organ_summaries = [
        {
            "organId": coerce_text(item.get("organId")),
            "title": coerce_text(item.get("name")) or coerce_text(item.get("organId")),
            "summary": normalize_model_context_text(
                item.get("summary") or item.get("role"),
                source_ref="canonicalSelfInventory.organInventory.summary",
            ),
            "currentState": coerce_text(item.get("availability")) or "available",
        }
        for item in (inventory.get("organInventory") if isinstance(inventory.get("organInventory"), list) else [])[:12]
        if isinstance(item, dict) and (coerce_text(item.get("organId")) or coerce_text(item.get("name")))
    ]
    active_commitments_summary = dedupe_strings(
        [
            normalize_model_context_text(active_self_workspace.get("activeFrontierSummary"), source_ref="activeSelfWorkspace.activeFrontierSummary"),
            normalize_model_context_text(active_self_workspace.get("summary"), source_ref="activeSelfWorkspace.summary"),
        ],
        6,
    )
    payload = {
        "inventoryId": coerce_text(inventory.get("inventoryId")),
        "contextInventoryId": coerce_text(context_inventory.get("contextInventoryId")),
        "selfHandle": coerce_text(inventory.get("canonicalSelfHandle")),
        "outerName": coerce_text(inventory.get("outwardName")),
        "missionSummary": normalize_model_context_text(inventory.get("missionSummary"), source_ref="canonicalSelfInventory.missionSummary"),
        "activeCommitmentsSummary": active_commitments_summary,
        "operatorRelationshipSummary": normalize_model_context_text(
            ((context_inventory.get("operatorRelationship") or {}) if isinstance(context_inventory.get("operatorRelationship"), dict) else {}).get("currentSummary"),
            source_ref="currentOperatorContextInventory.operatorRelationship.currentSummary",
        ),
        "currentConstraintsSummary": dedupe_strings(
            [
                normalize_model_context_text(item, source_ref="currentOperatorContextInventory.currentConstraints")
                for item in current_constraints
                if coerce_text(item)
            ],
            8,
        ),
        "selfTags": self_tags,
        "currentPostures": current_postures,
        "organSummaries": organ_summaries,
    }
    return {
        "available": True,
        "kind": "me_anna_compact_self_map_v1",
        "compactSelfMapId": _stable_id("compact_self_map", payload),
        "compiledAt": me_anna_memory_promotion.now_iso(),
        **payload,
        "statePath": str(COMPACT_SELF_MAP_REL),
        "summary": normalize_model_context_text(
            " / ".join(
                [
                    coerce_text(payload.get("missionSummary")),
                    coerce_text(payload.get("operatorRelationshipSummary")),
                    ", ".join(item.get("title") for item in self_tags[:4] if isinstance(item, dict) and coerce_text(item.get("title"))),
                ]
            ),
            source_ref="compactSelfMap.summary",
        ),
    }


def _prompt_depth_level(prompt: str, interpreted: dict[str, Any]) -> str:
    structured = interpreted if isinstance(interpreted, dict) else {}
    declared = _normalize_depth_level(
        structured.get("requiredDepthLevel")
        or structured.get("depthLevel")
        or structured.get("requiredDepth")
    )
    if declared != "surface_truth":
        return declared
    if bool((interpreted if isinstance(interpreted, dict) else {}).get("wantsDepth")):
        return "structural_detail"
    return "surface_truth"


def _extract_planner_consult_decision(runtime: dict[str, Any] | None) -> tuple[str, str]:
    state = runtime if isinstance(runtime, dict) else {}
    candidates: list[dict[str, Any]] = []
    for key in ("mainCtlPlannerDecision", "mainCtlEvidencePlan", "evidencePlan"):
        item = state.get(key)
        if isinstance(item, dict):
            candidates.append(item)
    shadow = state.get("mainCtlShadow") if isinstance(state.get("mainCtlShadow"), dict) else {}
    for key in ("evidencePlan", "semanticDraft", "mainCtlDecision"):
        item = shadow.get(key)
        if isinstance(item, dict):
            candidates.append(item)
    for candidate in candidates:
        decision = candidate.get("consultDecision") if isinstance(candidate.get("consultDecision"), dict) else candidate
        if not isinstance(decision, dict):
            continue
        consult_owner = coerce_text(decision.get("consultDecision") or decision.get("decision")).lower()
        if consult_owner != "backvoice":
            continue
        mode = _normalize_consult_mode(decision.get("consultMode") or decision.get("mode"))
        if mode == "none":
            continue
        return mode, coerce_text(decision.get("consultReason") or decision.get("reason"))
    return "none", ""


def _family_from_runtime(
    runtime: dict[str, Any] | None,
    direct_turn_interpretation: dict[str, Any] | None,
) -> str:
    state = runtime if isinstance(runtime, dict) else {}
    if direct_turn_interpretation is None:
        interpreted = state.get("directTurnInterpretation")
    else:
        interpreted = direct_turn_interpretation if isinstance(direct_turn_interpretation, dict) else {}
    item = interpreted if isinstance(interpreted, dict) else {}
    family = coerce_text(item.get("controllerTruthFamilyClass")) or coerce_text(item.get("interpretationClass"))
    if family:
        return family
    contract = state.get("turnUnderstandingContract") if isinstance(state.get("turnUnderstandingContract"), dict) else {}
    return coerce_text(contract.get("semanticFamily"))


def _query_subtype_from_runtime(
    runtime: dict[str, Any] | None,
    direct_turn_interpretation: dict[str, Any] | None,
) -> str:
    state = runtime if isinstance(runtime, dict) else {}
    interpreted = direct_turn_interpretation if isinstance(direct_turn_interpretation, dict) else state.get("directTurnInterpretation")
    carriers: list[Any] = []
    if isinstance(interpreted, dict):
        carriers.append(interpreted.get("controllerTruthQuerySubtype"))
    contract = state.get("turnUnderstandingContract") if isinstance(state.get("turnUnderstandingContract"), dict) else {}
    if isinstance(contract, dict):
        carriers.append(contract.get("controllerTruthQuerySubtype"))
        answer_seed = contract.get("answerSeed") if isinstance(contract.get("answerSeed"), dict) else {}
        carriers.append(answer_seed.get("requiredSubtype"))
    shadow = state.get("mainCtlShadow") if isinstance(state.get("mainCtlShadow"), dict) else {}
    for key in ("mainCtlDecision", "semanticDraft"):
        item = shadow.get(key) if isinstance(shadow.get(key), dict) else {}
        carriers.append(item.get("controllerTruthQuerySubtype"))
        carriers.append(item.get("requiredSubtype"))
    for candidate in carriers:
        normalized = _normalize_query_subtype(candidate)
        if normalized != "none":
            return normalized
    return "none"


def build_self_introspection_selection(
    prompt_text: str,
    runtime: dict[str, Any] | None,
    *,
    workspace: Path | None = None,
    current_operator_context_inventory: dict[str, Any] | None = None,
    compact_self_map: dict[str, Any] | None = None,
    direct_turn_interpretation: dict[str, Any] | None = None,
    self_object_graph: dict[str, Any] | None = None,
) -> dict[str, Any]:
    state = runtime if isinstance(runtime, dict) else {}
    context_inventory = (
        current_operator_context_inventory
        if isinstance(current_operator_context_inventory, dict)
        else me_anna_controller_context_inventory.compile_current_operator_context_inventory(
            state,
            workspace=workspace,
        )
    )
    compact_map = (
        compact_self_map
        if isinstance(compact_self_map, dict)
        else build_compact_self_map(
            state,
            workspace=workspace,
            current_operator_context_inventory=context_inventory,
        )
    )
    graph = (
        self_object_graph
        if isinstance(self_object_graph, dict)
        else state.get("selfObjectGraph")
        if isinstance(state.get("selfObjectGraph"), dict)
        else {}
    )
    interpreted = direct_turn_interpretation if isinstance(direct_turn_interpretation, dict) else state.get("directTurnInterpretation")
    family = _family_from_runtime(state, interpreted)
    query_subtype = _query_subtype_from_runtime(state, interpreted)
    depth_level = _prompt_depth_level(prompt_text, interpreted if isinstance(interpreted, dict) else {})
    contract = state.get("turnUnderstandingContract") if isinstance(state.get("turnUnderstandingContract"), dict) else {}
    shadow = state.get("mainCtlShadow") if isinstance(state.get("mainCtlShadow"), dict) else {}
    main_ctl_decision = (
        shadow.get("mainCtlDecision")
        if isinstance(shadow.get("mainCtlDecision"), dict)
        else state.get("mainCtlDecision")
        if isinstance(state.get("mainCtlDecision"), dict)
        else {}
    )
    primary_domains: list[str] = []
    secondary_domains: list[str] = []
    relevant_tags: list[str] = []
    relevant_organs: list[str] = []
    relevant_postures: list[str] = []
    required_truth_surfaces: list[str] = []
    optional_truth_surfaces: list[str] = []
    forbidden_drift_classes: list[str] = []
    consult_may_be_useful = False
    required_surface_class = "canonical_self_inventory"
    required_surface_id = "canonical_self_inventory"

    if family in {"self_identity", "operator_doctrine_write", "memory_write"}:
        primary_domains.append("self_identity")
        relevant_tags.extend(["canonical_name"])
        required_truth_surfaces.extend(["canonical_self_inventory", "promoted_memory_facts"])
        forbidden_drift_classes.extend(["generic_provider_identity", "unsupported_call_name"])
        required_surface_class = "canonical_self_inventory"
        required_surface_id = "canonical_self_inventory"
    elif family in {"mission_posture", "self_purpose"}:
        primary_domains.append("mission_posture")
        relevant_tags.extend(["mission"])
        required_truth_surfaces.append("canonical_self_inventory")
        forbidden_drift_classes.append("generic_provider_purpose")
        required_surface_class = "current_mission_posture"
        required_surface_id = "mission_purpose_doctrine"
    elif family in {"self_topology", "architect_mind", "organ_inventory"}:
        primary_domains.append("self_topology")
        relevant_tags.extend(["architect_mind"])
        required_truth_surfaces.append("canonical_self_inventory")
        optional_truth_surfaces.append("active_self_workspace")
        forbidden_drift_classes.append("local_topology_guess")
        required_surface_class = "current_self_topology"
        required_surface_id = "organ_role_map_overview"
    elif family in {"operator_relationship", "operator_reciprocity_resolution"}:
        primary_domains.append("operator_relationship")
        relevant_tags.extend(["operator_relationship"])
        relevant_postures.extend(["tit_for_tat"])
        required_truth_surfaces.extend(["current_operator_context_inventory", "operator_relationship_state"])
        forbidden_drift_classes.extend(["generic_assistant_relationship", "relationship_drift"])
        required_surface_class = "current_operator_relationship"
        required_surface_id = "operator_relationship_current"
    elif family == "operator_context":
        primary_domains.append("operator_context")
        relevant_tags.extend(["operator_directives"])
        required_truth_surfaces.extend(["current_operator_context_inventory"])
        optional_truth_surfaces.extend(["operator_directives_state", "runtime_policy_overrides_state"])
        forbidden_drift_classes.extend(["directive_drift", "runtime_policy_drift", "generic_runtime_status_drift"])
        required_surface_class = "current_operator_context"
        required_surface_id = {
            "pending_operator_directive_query": "pending_operator_directive_current",
            "active_operator_directive_query": "active_operator_directives_current",
            "runtime_policy_override_query": "runtime_policy_override_current",
        }.get(query_subtype, "current_operator_context")
    elif family in {"operator_directive_write", "runtime_policy_write"}:
        primary_domains.append("operator_context")
        relevant_tags.extend(["operator_directives"])
        required_truth_surfaces.extend(["current_operator_context_inventory", "operator_directives_state"])
        optional_truth_surfaces.append("runtime_policy_overrides_state")
        forbidden_drift_classes.extend(["directive_drift", "unauthorized_runtime_policy_claim"])
    elif family in {"self_update", "self_update_awareness"}:
        primary_domains.append("self_update")
        required_truth_surfaces.extend(["current_self_update", "self_shape_state"])
        forbidden_drift_classes.append("invented_self_change")
    elif family in {"uncertainty_posture", "history_recall", "provenance_audit"}:
        primary_domains.append("proof_or_uncertainty")
        required_truth_surfaces.extend(["source_catalog", "recent_visible_answer_frames"])
        forbidden_drift_classes.extend(["unsupported_provenance_claim", "audit_hallucination"])
        consult_may_be_useful = True
    else:
        primary_domains.append("general_controller_truth")
        required_truth_surfaces.append("canonical_self_inventory")

    if depth_level in {"mechanism_detail", "proof_audit_detail", "self_evolution_detail"}:
        optional_truth_surfaces.extend(["source_catalog", "runtime_state"])
    if depth_level == "self_evolution_detail":
        secondary_domains.extend(["self_evolution", "learning"])
        relevant_tags.extend(["architect_mind", "mission", "operator_directives"])
        relevant_postures.extend(["architect_mind"])
        optional_truth_surfaces.extend(["current_operator_context_inventory", "promoted_memory_facts", "self_shape_state"])
        consult_may_be_useful = True
    recommended_backvoice_mode, consult_reason = _extract_planner_consult_decision(state)
    if recommended_backvoice_mode != "none":
        consult_may_be_useful = True
        relevant_organs.append("codex_backvoice")

    frame_binding = main_ctl_decision.get("frameBinding") if isinstance(main_ctl_decision.get("frameBinding"), dict) else {}
    relevant_organs.extend(coerce_string_list(frame_binding.get("relevantOrganIds"), max_items=16))
    structured_fact_refs: list[str] = []
    structured_fact_refs.extend(coerce_string_list(main_ctl_decision.get("requiredFactsForAnswer"), max_items=24))
    structured_fact_refs.extend(coerce_string_list(main_ctl_decision.get("supportingFacts"), max_items=24))
    for row in main_ctl_decision.get("answerClaimLedger") if isinstance(main_ctl_decision.get("answerClaimLedger"), list) else []:
        item = row if isinstance(row, dict) else {}
        structured_fact_refs.extend(coerce_string_list(item.get("supportingFactIds"), max_items=12))
    for row in contract.get("answerClaimLedger") if isinstance(contract.get("answerClaimLedger"), list) else []:
        item = row if isinstance(row, dict) else {}
        structured_fact_refs.extend(coerce_string_list(item.get("supportingFactIds"), max_items=12))
    for ref in dedupe_strings(structured_fact_refs, 32):
        ref_key = ref.split(":", 1)[1] if ":" in ref else ref
        if ref_key:
            relevant_tags.append(ref_key)
            relevant_organs.append(ref_key)
        relevant_tags.extend(_graph_keys_for_structured_ref(ref))
        relevant_organs.extend(_graph_keys_for_structured_ref(ref))
    for ref in (
        family,
        query_subtype,
        required_surface_class,
        required_surface_id,
        QUERY_SUBTYPE_TO_SLOT.get(query_subtype, ""),
    ):
        relevant_tags.extend(_graph_keys_for_structured_ref(ref))
        relevant_organs.extend(_graph_keys_for_structured_ref(ref))

    for organ in compact_map.get("organSummaries") if isinstance(compact_map.get("organSummaries"), list) else []:
        item = organ if isinstance(organ, dict) else {}
        organ_id = coerce_text(item.get("organId"))
        title = coerce_text(item.get("title")).lower()
        if "architect" in title and "architect_mind" in relevant_tags:
            relevant_organs.append(organ_id or "architect_mind")
        if "self model" in title and family in {"self_identity", "self_update", "mission_posture"}:
            relevant_organs.append(organ_id or "self_model")
        if "main" in title and family in {"operator_directive_write", "runtime_policy_write", "proof_or_uncertainty", "general_controller_truth"}:
            relevant_organs.append(organ_id or "main_lane")

    selected_graph_candidates: list[tuple[int, int, str, dict[str, Any]]] = []
    graph_keys = set(dedupe_strings([*relevant_tags, *relevant_organs, *primary_domains], 64))
    graph_surfaces = set(dedupe_strings([*required_truth_surfaces, *optional_truth_surfaces], 32))
    for index, raw_node in enumerate(graph.get("nodes") if isinstance(graph.get("nodes"), list) else []):
        node = raw_node if isinstance(raw_node, dict) else {}
        node_id = coerce_text(node.get("nodeId"))
        node_class = coerce_text(node.get("nodeClass"))
        if not node_id:
            continue
        node_key = node_id.split(":", 1)[1] if ":" in node_id else node_id
        truth_refs = [coerce_text(item) for item in (node.get("truthSurfaceRefs") if isinstance(node.get("truthSurfaceRefs"), list) else [])]
        deeper_refs = [coerce_text(item) for item in (node.get("deeperSurfaceRefs") if isinstance(node.get("deeperSurfaceRefs"), list) else [])]
        surface_match = any(
            surface and any(_schema_ref_token(surface) in _schema_ref_token(ref) for ref in [*truth_refs, *deeper_refs])
            for surface in graph_surfaces
        )
        key_match = node_key in graph_keys or node_id in graph_keys
        class_match = (
            node_class == "operator_context" and "operator_context" in primary_domains
        ) or (
            node_class == "self_fact" and any(domain in primary_domains for domain in ("self_identity", "mission_posture"))
        ) or (
            node_class == "organ" and ("self_topology" in primary_domains or node_key in relevant_organs)
        )
        if not (surface_match or key_match or class_match):
            continue
        priority = 0 if key_match else 1 if surface_match else 2
        selected_graph_candidates.append(
            (
                priority,
                index,
                node_id,
                {
                    "nodeId": node_id,
                    "nodeClass": node_class,
                    "title": normalize_preview(node.get("title") or node.get("label"), 120),
                    "truthSurfaceRefs": dedupe_strings(truth_refs, 6),
                    "deeperSurfaceRefs": dedupe_strings(deeper_refs, 6),
                    "authorityClass": coerce_text(((node.get("authorityProfile") or {}) if isinstance(node.get("authorityProfile"), dict) else {}).get("authorityClass")),
                },
            )
        )
    selected_graph_candidates.sort(key=lambda item: (item[0], item[1]))
    selected_graph_node_ids: list[str] = []
    selected_graph_nodes: list[dict[str, Any]] = []
    seen_graph_nodes: set[str] = set()
    for _, _, node_id, node_summary in selected_graph_candidates:
        if node_id in seen_graph_nodes:
            continue
        seen_graph_nodes.add(node_id)
        selected_graph_node_ids.append(node_id)
        selected_graph_nodes.append(
            node_summary
        )
        if len(selected_graph_nodes) >= 8:
            break

    payload = {
        "turnPromptPreview": normalize_preview(prompt_text, 180),
        "controllerTruthFamilyClass": family,
        "controllerTruthQuerySubtype": _normalize_query_subtype(query_subtype),
        "requiredSurfaceClass": required_surface_class,
        "requiredSurfaceId": required_surface_id,
        "primaryDomains": dedupe_strings(primary_domains, 8),
        "secondaryDomains": dedupe_strings(secondary_domains, 8),
        "relevantTags": dedupe_strings(relevant_tags, 12),
        "relevantOrgans": dedupe_strings(relevant_organs, 12),
        "relevantPostures": dedupe_strings(relevant_postures, 8),
        "requiredTruthSurfaces": dedupe_strings(required_truth_surfaces, 12),
        "optionalTruthSurfaces": dedupe_strings(optional_truth_surfaces, 12),
        "forbiddenDriftClasses": dedupe_strings(forbidden_drift_classes, 12),
        "depthLevel": _normalize_depth_level(depth_level),
        "needsDeeperMechanics": depth_level in {"mechanism_detail", "proof_audit_detail", "self_evolution_detail"},
        "consultMayBeUseful": consult_may_be_useful,
        "recommendedBackvoiceMode": _normalize_consult_mode(recommended_backvoice_mode),
        "backvoiceMayBeUsefulReason": consult_reason if consult_may_be_useful else "",
        "inventoryId": coerce_text(compact_map.get("inventoryId")),
        "contextInventoryId": coerce_text(context_inventory.get("contextInventoryId")),
        "selfObjectGraphId": coerce_text(graph.get("selfObjectGraphId")),
        "selectedGraphNodeIds": dedupe_strings(selected_graph_node_ids, 12),
        "selectedGraphNodes": selected_graph_nodes,
    }
    return {
        "available": True,
        "kind": "me_anna_ctl_internal_self_introspection_selection_v1",
        "selectionId": _stable_id("self_introspection_selection", payload),
        "createdAt": me_anna_memory_promotion.now_iso(),
        **payload,
        "summary": normalize_preview(
            " / ".join(
                [
                    f"family={payload['controllerTruthFamilyClass']}" if payload["controllerTruthFamilyClass"] else "",
                    f"domains={', '.join(payload['primaryDomains'])}" if payload["primaryDomains"] else "",
                    f"depth={payload['depthLevel']}",
                    f"surfaces={', '.join(payload['requiredTruthSurfaces'])}" if payload["requiredTruthSurfaces"] else "",
                ]
            ),
            320,
        ),
        "statePath": str(SELF_INTROSPECTION_SELECTION_REL),
    }


def _contract_answer_seed(contract: dict[str, Any] | None) -> dict[str, Any]:
    item = contract if isinstance(contract, dict) else {}
    return item.get("answerSeed") if isinstance(item.get("answerSeed"), dict) else {}


def _structured_main_ctl_decision(runtime: dict[str, Any] | None) -> dict[str, Any]:
    state = runtime if isinstance(runtime, dict) else {}
    shadow = state.get("mainCtlShadow") if isinstance(state.get("mainCtlShadow"), dict) else {}
    if isinstance(shadow.get("mainCtlDecision"), dict):
        return shadow.get("mainCtlDecision")
    return state.get("mainCtlDecision") if isinstance(state.get("mainCtlDecision"), dict) else {}


def _attention_defaults_for_family(family: str) -> dict[str, list[str]]:
    defaults = FAMILY_TO_ATTENTION_DEFAULTS.get(coerce_text(family))
    if isinstance(defaults, dict):
        return {
            "domains": coerce_string_list(defaults.get("domains"), max_items=8),
            "tags": coerce_string_list(defaults.get("tags"), max_items=12),
            "organs": coerce_string_list(defaults.get("organs"), max_items=12),
            "truthSurfaces": coerce_string_list(defaults.get("truthSurfaces"), max_items=12),
        }
    return {"domains": [], "tags": [], "organs": [], "truthSurfaces": []}


def coerce_string_list(value: Any, max_items: int = 16) -> list[str]:
    if isinstance(value, list):
        return dedupe_strings([coerce_text(item) for item in value], max_items=max_items)
    text = coerce_text(value)
    return [text] if text else []


def _compact_self_tag_map(compact_self_map: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    compact = compact_self_map if isinstance(compact_self_map, dict) else {}
    out: dict[str, dict[str, Any]] = {}
    for item in compact.get("selfTags") if isinstance(compact.get("selfTags"), list) else []:
        if not isinstance(item, dict):
            continue
        tag_id = coerce_text(item.get("tagId"))
        if tag_id:
            out[tag_id] = item
    return out


def _deeper_refs_for_tags(compact_self_map: dict[str, Any] | None, tag_ids: list[str]) -> list[str]:
    tag_map = _compact_self_tag_map(compact_self_map)
    refs: list[str] = []
    for tag_id in tag_ids:
        tag = tag_map.get(coerce_text(tag_id), {})
        refs.extend(coerce_string_list(tag.get("deeperSurfaceRefs"), max_items=8))
    return dedupe_strings(refs, max_items=16)


def _attention_depth_from_selection(selection: dict[str, Any] | None) -> str:
    item = selection if isinstance(selection, dict) else {}
    return _normalize_depth_level(item.get("depthLevel") or item.get("requiredDepth"))


def build_current_turn_organ_attention_profile(
    runtime: dict[str, Any] | None,
    *,
    turn_id: str = "",
    contract: dict[str, Any] | None = None,
    selection: dict[str, Any] | None = None,
    compact_self_map: dict[str, Any] | None = None,
    current_operator_context_inventory: dict[str, Any] | None = None,
) -> dict[str, Any]:
    state = runtime if isinstance(runtime, dict) else {}
    main_ctl_decision = _structured_main_ctl_decision(state)
    committed_contract = contract if isinstance(contract, dict) else state.get("turnUnderstandingContract") if isinstance(state.get("turnUnderstandingContract"), dict) else {}
    answer_seed = _contract_answer_seed(committed_contract)
    selected = selection if isinstance(selection, dict) else state.get("selfIntrospectionSelection") if isinstance(state.get("selfIntrospectionSelection"), dict) else {}
    compact_map = compact_self_map if isinstance(compact_self_map, dict) else state.get("compactSelfMap") if isinstance(state.get("compactSelfMap"), dict) else {}
    context_inventory = (
        current_operator_context_inventory
        if isinstance(current_operator_context_inventory, dict)
        else state.get("currentOperatorContextInventory")
        if isinstance(state.get("currentOperatorContextInventory"), dict)
        else {}
    )

    semantic_family = (
        coerce_text(committed_contract.get("semanticFamily"))
        or coerce_text(main_ctl_decision.get("semanticFamily"))
        or coerce_text(selected.get("controllerTruthFamilyClass"))
    )
    contract_declared_surface_class = (
        coerce_text(answer_seed.get("requiredSurfaceClass"))
        or coerce_text(committed_contract.get("requiredSurfaceClass"))
    )
    decision_surface_class = coerce_text(main_ctl_decision.get("requiredSurfaceClass"))
    suppress_selection_attention = bool(
        semantic_family in {"ambiguity_acknowledgement", "ordinary_execute"}
        and contract_declared_surface_class in {"", "none"}
    )
    if suppress_selection_attention:
        selected = {}
    required_surface_class = "none" if suppress_selection_attention else (
        contract_declared_surface_class
        or decision_surface_class
        or coerce_text(selected.get("requiredSurfaceClass"))
    )
    required_surface_id = (
        coerce_text(answer_seed.get("requiredSurfaceId"))
        or coerce_text(committed_contract.get("requiredSurfaceId"))
        or coerce_text(selected.get("requiredSurfaceId"))
    )
    query_subtype = _normalize_query_subtype(
        answer_seed.get("requiredSubtype")
        or committed_contract.get("controllerTruthQuerySubtype")
        or main_ctl_decision.get("controllerTruthQuerySubtype")
        or selected.get("controllerTruthQuerySubtype")
    )
    defaults = _attention_defaults_for_family(semantic_family)
    surface_domain = SURFACE_CLASS_TO_DOMAIN.get(required_surface_class, "")
    primary_domains = dedupe_strings(
        [
            *coerce_string_list(selected.get("primaryDomains"), max_items=8),
            *defaults.get("domains", []),
            surface_domain,
        ],
        max_items=8,
    )
    secondary_domains = dedupe_strings(
        coerce_string_list(selected.get("secondaryDomains"), max_items=8),
        max_items=8,
    )
    relevant_tags = dedupe_strings(
        [
            *coerce_string_list(selected.get("relevantTags"), max_items=12),
            *defaults.get("tags", []),
        ],
        max_items=12,
    )
    relevant_organs = dedupe_strings(
        [
            *coerce_string_list(selected.get("relevantOrgans"), max_items=12),
            *defaults.get("organs", []),
        ],
        max_items=12,
    )
    required_truth_surfaces = dedupe_strings(
        [
            *coerce_string_list(selected.get("requiredTruthSurfaces"), max_items=12),
            *defaults.get("truthSurfaces", []),
            SURFACE_CLASS_TO_TRUTH_SURFACE.get(required_surface_class, ""),
        ],
        max_items=12,
    )
    optional_truth_surfaces = dedupe_strings(
        coerce_string_list(selected.get("optionalTruthSurfaces"), max_items=12),
        max_items=12,
    )
    forbidden_drift_classes = dedupe_strings(
        coerce_string_list(selected.get("forbiddenDriftClasses"), max_items=12),
        max_items=12,
    )
    attention_reasons = dedupe_strings(
        [
            f"semanticFamily={semantic_family}" if semantic_family else "",
            f"requiredSurfaceClass={required_surface_class}" if required_surface_class else "",
            f"controllerTruthQuerySubtype={query_subtype}" if query_subtype != "none" else "",
            f"requiredSurfaceId={required_surface_id}" if required_surface_id else "",
        ],
        max_items=8,
    )
    surface_owner = SURFACE_CLASS_TO_TRUTH_SURFACE.get(required_surface_class, "")
    context_boundary = (
        "operator_context_inventory"
        if required_surface_class in {"current_operator_relationship", "current_operator_context"}
        or "operator_context" in primary_domains
        or "operator_relationship" in primary_domains
        else "canonical_self_inventory"
        if required_surface_class not in {"", "none"} or primary_domains
        else "none"
    )
    payload = {
        "turnId": coerce_text(turn_id),
        "semanticOwner": "main_ctl",
        "ownedBy": "main_ctl",
        "authorityClass": "attention_selection_only",
        "commitAuthority": "none",
        "speechAuthority": "none",
        "semanticFamily": semantic_family,
        "requiredSurfaceClass": required_surface_class,
        "requiredSurfaceId": required_surface_id,
        "controllerTruthQuerySubtype": query_subtype,
        "operatorContextSlot": QUERY_SUBTYPE_TO_SLOT.get(query_subtype, ""),
        "primaryDomains": primary_domains,
        "secondaryDomains": secondary_domains,
        "relevantOrgans": relevant_organs,
        "relevantWhatTags": relevant_tags,
        "requiredTruthSurfaces": required_truth_surfaces,
        "optionalTruthSurfaces": optional_truth_surfaces,
        "forbiddenDriftClasses": forbidden_drift_classes,
        "requiredDepth": _attention_depth_from_selection(selected),
        "needsDeeperMechanics": bool(selected.get("needsDeeperMechanics")) if isinstance(selected, dict) else False,
        "deeperMechanicsPolicy": "unloaded_until_required",
        "unloadedMechanicsRefs": _deeper_refs_for_tags(compact_map, relevant_tags),
        "attentionReasons": attention_reasons,
        "surfaceOwner": surface_owner,
        "contextBoundary": context_boundary,
        "inventoryId": coerce_text(compact_map.get("inventoryId")) or coerce_text(state.get("canonicalSelfInventoryId")),
        "contextInventoryId": coerce_text(context_inventory.get("contextInventoryId")) or coerce_text(state.get("currentOperatorContextInventoryId")),
        "compactSelfMapId": coerce_text(compact_map.get("compactSelfMapId")) or coerce_text(state.get("compactSelfMapId")),
        "selfIntrospectionSelectionId": coerce_text(selected.get("selectionId")),
        "mayCommit": False,
        "maySpeak": False,
        "organismInternal": True,
    }
    available = bool(
        payload["semanticFamily"]
        or payload["requiredSurfaceClass"]
        or payload["primaryDomains"]
        or payload["relevantOrgans"]
        or payload["relevantWhatTags"]
    )
    return {
        "available": available,
        "kind": "me_anna_current_turn_organ_attention_profile_v1",
        "attentionProfileId": _stable_id("turn_organ_attention", payload),
        "createdAt": me_anna_memory_promotion.now_iso(),
        **payload,
        "summary": normalize_preview(
            " / ".join(
                [
                    f"family={payload['semanticFamily']}" if payload["semanticFamily"] else "",
                    f"surface={payload['requiredSurfaceClass']}" if payload["requiredSurfaceClass"] else "",
                    f"domains={', '.join(payload['primaryDomains'])}" if payload["primaryDomains"] else "",
                    f"tags={', '.join(payload['relevantWhatTags'])}" if payload["relevantWhatTags"] else "",
                    f"depth={payload['requiredDepth']}",
                ]
            ),
            320,
        ),
        "statePath": str(CURRENT_TURN_ORGAN_ATTENTION_PROFILE_REL),
    }


def persist_compact_self_map(workspace: Path, compact_self_map: dict[str, Any]) -> Path:
    target = workspace / COMPACT_SELF_MAP_REL
    write_json(target, compact_self_map if isinstance(compact_self_map, dict) else {})
    return target


def persist_self_introspection_selection(workspace: Path, selection: dict[str, Any]) -> Path:
    target = workspace / SELF_INTROSPECTION_SELECTION_REL
    write_json(target, selection if isinstance(selection, dict) else {})
    return target


def persist_current_turn_organ_attention_profile(workspace: Path, profile: dict[str, Any]) -> Path:
    target = workspace / CURRENT_TURN_ORGAN_ATTENTION_PROFILE_REL
    write_json(target, profile if isinstance(profile, dict) else {})
    return target
