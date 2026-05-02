#!/usr/bin/env python3
"""Compile the canonical self inventory for ME-ANNA."""

from __future__ import annotations

import hashlib
import json
import re
import time
from functools import lru_cache
from pathlib import Path
from typing import Any

import me_anna_memory_promotion
import me_anna_source_catalog


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
ORGANISM_CONTRACT_REL = Path("brain") / "config" / "me_anna_organism_contract.json"
SELF_DOCTRINE_REGISTRY_REL = Path("brain") / "config" / "me_anna_self_doctrine_registry.json"
SELF_TOPOLOGY_REGISTRY_REL = Path("brain") / "config" / "me_anna_self_topology_registry.json"
ORGANISM_IDENTITY_STATE_REL = Path("brain") / "_state" / "lifecycle" / "organism-identity-state.json"
CANONICAL_SELF_INVENTORY_REL = Path("brain") / "_state" / "lifecycle" / "canonical-self-inventory.json"
SELF_CONSTITUTION_PACKET_REL = Path("docs") / "ME_ANNA_SELF_EVOLUTION_CONSTITUTION_PACKET_2026-03-12.md"
SELF_CONSTITUTION_CHECKPOINT_REL = Path("docs") / "ME_ANNA_SELF_EVOLUTION_CONSTITUTION_IMPLEMENTATION_CHECKPOINT_2026-03-12.md"
SELF_MEMORY_IDENTITY_REL = Path("memory") / "2026-03-17-1752.md"
LEGACY_TRUNCATED_CONTEXT_RE = re.compile(r"\s*\[legacy_truncated_context_omitted source=[^\]]+\]\s*")


def _coerce_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        text = value
    else:
        text = str(value)
    text = LEGACY_TRUNCATED_CONTEXT_RE.sub(" ", text)
    return text.strip()


def _preview(value: Any, limit: int = 220) -> str:
    # Canonical inventory fields are controller-truth/model-facing text, not
    # previews. Keep the helper name for compatibility with older callsites,
    # but do not truncate here.
    text = re.sub(r"\s+", " ", _coerce_text(value)).strip()
    return text


def _stable_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _looks_truncated(value: Any) -> bool:
    text = _coerce_text(value)
    return bool(text) and (text.endswith("...") or text.endswith("…") or text.endswith("â€¦"))


def _organ_inventory_summary_from_items(items: Any) -> str:
    organ_items = items if isinstance(items, list) else []
    parts: list[str] = []
    for item in organ_items:
        if not isinstance(item, dict):
            continue
        label = _coerce_text(item.get("label") or item.get("name") or item.get("organId"))
        summary = _coerce_text(item.get("selfFactSummary") or item.get("summary") or item.get("role"))
        if label and summary:
            parts.append(f"{label}: {summary}")
        elif summary:
            parts.append(summary)
        elif label:
            parts.append(label)
    return " ".join(parts)


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _dedupe(values: Any, *, limit: int = 12) -> list[str]:
    if not isinstance(values, list):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for raw in values:
        text = _coerce_text(raw)
        if not text:
            continue
        key = text.casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(text)
        if len(out) >= max(1, int(limit)):
            break
    return out


@lru_cache(maxsize=None)
def _read_text_cached(path_str: str) -> str:
    path = Path(path_str)
    if not path.exists():
        return ""
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8", errors="replace")


@lru_cache(maxsize=None)
def _read_json_cached(path_str: str) -> dict[str, Any]:
    text = _read_text_cached(path_str)
    if not text:
        return {}
    try:
        item = json.loads(text)
    except json.JSONDecodeError:
        return {}
    return item if isinstance(item, dict) else {}


def _workspace_file(rel_path: Path) -> Path:
    return WORKSPACE_ROOT / rel_path


def _default_json(rel_path: Path) -> dict[str, Any]:
    return _read_json_cached(str(_workspace_file(rel_path)))


def _default_text(rel_path: Path) -> str:
    return _read_text_cached(str(_workspace_file(rel_path)))


def _extract_first_what() -> str:
    for rel_path in (SELF_CONSTITUTION_PACKET_REL, SELF_CONSTITUTION_CHECKPOINT_REL):
        text = _default_text(rel_path)
        if not text:
            continue
        match = re.search(r"first\s+`?WHAT`?\s+(?:remains|=)\s+([^\s.]+)", text, flags=re.IGNORECASE)
        if match:
            return _coerce_text(match.group(1)).strip("`")
    return ""


def _extract_memory_identity_statement() -> str:
    text = _default_text(SELF_MEMORY_IDENTITY_REL)
    if not text:
        return ""
    for line in text.splitlines():
        if "bounded operator-facing self-system named" in line:
            cleaned = _coerce_text(line)
            if "; themes=" in cleaned:
                cleaned = cleaned.split("; themes=", 1)[0].strip()
            if cleaned.startswith("- Self model: "):
                cleaned = cleaned[len("- Self model: ") :].strip()
            return cleaned.rstrip(".") + "."
    return ""


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _resolve_catalog(
    workspace: Path,
    runtime: dict[str, Any],
    source_catalog: dict[str, Any] | None,
) -> dict[str, Any]:
    item = source_catalog if isinstance(source_catalog, dict) else runtime.get("sourceCatalog")
    if isinstance(item, dict) and item:
        return item
    return me_anna_source_catalog.resolve_source_catalog(workspace, include_payload=False)


def _catalog_truth_refs(catalog: dict[str, Any]) -> list[str]:
    refs = catalog.get("truthRefs") if isinstance(catalog.get("truthRefs"), list) else []
    return _dedupe([_coerce_text(item) for item in refs], limit=24)


def _catalog_source_digests(catalog: dict[str, Any]) -> dict[str, str]:
    payload = catalog.get("sourceDigests") if isinstance(catalog.get("sourceDigests"), dict) else {}
    out: dict[str, str] = {}
    for key, value in payload.items():
        digest = _coerce_text(value)
        if digest:
            out[_coerce_text(key)] = digest
    return out


def _canonical_name_block(
    *,
    self_handle: str,
    outer_name: str,
    allowed_call_names: list[str],
    forbidden_claims: list[str],
    name_meaning_summary: str,
    truth_refs: list[str],
    operator_bestowed_doctrine: dict[str, Any] | None = None,
) -> dict[str, Any]:
    block = {
        "selfHandle": self_handle,
        "outerName": outer_name,
        "fullDoctrinalName": outer_name,
        "allowedCallNames": allowed_call_names,
        "forbiddenUnsupportedCallNames": forbidden_claims,
        "nameMeaningSummary": name_meaning_summary,
        "nameMeaningEvidence": truth_refs[:6],
    }
    if isinstance(operator_bestowed_doctrine, dict) and operator_bestowed_doctrine.get("statements"):
        block["operatorBestowedDoctrine"] = operator_bestowed_doctrine
    return block


def _mission_block(summary: str) -> dict[str, Any]:
    return {
        "summary": _coerce_text(summary),
    }


def _authority_law_block(authority_law: str, same_self_rule: str) -> dict[str, Any]:
    return {
        "summary": _coerce_text(authority_law),
        "sameSelfRule": _coerce_text(same_self_rule),
    }


def _architect_mind_block(definition: str) -> dict[str, Any]:
    return {
        "summary": _coerce_text(definition),
    }


def _organs_block(organ_inventory: list[dict[str, Any]], summary: str) -> dict[str, Any]:
    return {
        "summary": _coerce_text(summary),
        "items": organ_inventory,
    }


def _style_and_posture_block(runtime: dict[str, Any]) -> dict[str, Any]:
    self_model = runtime.get("selfModel") if isinstance(runtime.get("selfModel"), dict) else {}
    return {
        "foregroundFocusSummary": _coerce_text(self_model.get("foregroundFocusSummary")),
        "activeSelfWorkspaceSummary": _coerce_text(self_model.get("activeSelfWorkspaceSummary")),
        "organAttentionProfileSummary": _coerce_text(self_model.get("organAttentionProfileSummary")),
    }


def _extract_what_stack(state: dict[str, Any]) -> list[str]:
    constitution = state.get("selfEvolutionConstitution") if isinstance(state.get("selfEvolutionConstitution"), dict) else {}
    what_classes = constitution.get("foundationalWhatClasses")
    if isinstance(what_classes, list):
        values = _dedupe([_coerce_text(item) for item in what_classes], limit=12)
        if values:
            return values
    text = _default_text(SELF_CONSTITUTION_PACKET_REL)
    if not text:
        return []
    bullets: list[str] = []
    capture = False
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.startswith("- Foundational `WHAT` classes are now explicit:"):
            capture = True
            continue
        if capture:
            if not line.startswith("- `"):
                break
            bullets.append(line.strip("- `").rstrip("`"))
    return _dedupe(bullets, limit=12)


def _extract_operator_bestowed_statements(doctrine_registry: dict[str, Any]) -> list[str]:
    identity = doctrine_registry.get("identityDoctrine") if isinstance(doctrine_registry.get("identityDoctrine"), dict) else {}
    bestowed = identity.get("operatorBestowedDoctrine") if isinstance(identity.get("operatorBestowedDoctrine"), dict) else {}
    return _dedupe([
        _coerce_text(item)
        for item in (bestowed.get("statements") if isinstance(bestowed.get("statements"), list) else [])
    ], limit=8)


def _operator_bestowed_doctrine_block(doctrine_registry: dict[str, Any]) -> dict[str, Any]:
    identity = doctrine_registry.get("identityDoctrine") if isinstance(doctrine_registry.get("identityDoctrine"), dict) else {}
    bestowed = identity.get("operatorBestowedDoctrine") if isinstance(identity.get("operatorBestowedDoctrine"), dict) else {}
    statements = _extract_operator_bestowed_statements(doctrine_registry)
    if not statements:
        return {}
    provenance_refs = _dedupe(
        [_coerce_text(item) for item in (bestowed.get("provenanceRefs") if isinstance(bestowed.get("provenanceRefs"), list) else [])],
        limit=16,
    )
    return {
        "summary": _coerce_text(bestowed.get("summary")) or statements[0],
        "statements": statements,
        "sourceRef": _coerce_text(bestowed.get("sourceRef")),
        "sourceSessionKey": _coerce_text(bestowed.get("sourceSessionKey")),
        "lastUpdatedAt": _coerce_text(bestowed.get("lastUpdatedAt")),
        "provenanceRefs": provenance_refs,
    }


def _find_organ_role(doctrine_registry: dict[str, Any], node_id: str) -> dict[str, Any]:
    for item in (doctrine_registry.get("organRoleMap") if isinstance(doctrine_registry.get("organRoleMap"), list) else []):
        if isinstance(item, dict) and _coerce_text(item.get("nodeId")) == node_id:
            return item
    return {}


def _extract_organ_inventory(
    organism_identity_state: dict[str, Any],
    topology_registry: dict[str, Any],
) -> list[dict[str, Any]]:
    explicit = organism_identity_state.get("explicitSelfFacts") if isinstance(organism_identity_state.get("explicitSelfFacts"), list) else []
    if explicit:
        out: list[dict[str, Any]] = []
        for item in explicit:
            if not isinstance(item, dict):
                continue
            out.append(
                {
                    "organId": _coerce_text(item.get("factId")),
                    "label": _coerce_text(item.get("label")),
                    "class": _coerce_text(item.get("class")),
                    "summary": _preview(item.get("summary"), 220),
                    "authorityClass": _coerce_text(item.get("authorityClass")),
                    "availability": _coerce_text(item.get("availability")),
                    "proofStatus": _coerce_text(item.get("proofStatus")),
                }
            )
        return out
    out = []
    for item in (topology_registry.get("organs") if isinstance(topology_registry.get("organs"), list) else []):
        if not isinstance(item, dict) or not bool(item.get("explicitSelfFactEligible")):
            continue
        out.append(
            {
                "organId": _coerce_text(item.get("organId")),
                "label": _coerce_text(item.get("name")),
                "class": _coerce_text(item.get("selfFactClass")) or _coerce_text(item.get("organClass")),
                "summary": _preview(item.get("selfFactSummary") or item.get("summary") or item.get("role"), 220),
                "authorityClass": _coerce_text(item.get("authorityClass")),
                "availability": _coerce_text(item.get("currentState")) or _coerce_text(item.get("defaultState")),
                "proofStatus": _coerce_text(item.get("health")) or "registry_only",
            }
        )
    return out


def _promoted_truth_refs(promoted_state: dict[str, Any] | None) -> list[str]:
    refs: list[str] = []
    for item in me_anna_memory_promotion.current_promoted_facts(promoted_state):
        refs.extend(item.get("truthRefs") if isinstance(item.get("truthRefs"), list) else [])
    return _dedupe([_coerce_text(item) for item in refs], limit=24)


def _promoted_fact_value(promoted_state: dict[str, Any] | None, *fact_ids: str) -> str:
    fact = me_anna_memory_promotion.select_current_promoted_fact(promoted_state, fact_ids=[item for item in fact_ids if _coerce_text(item)])
    return _coerce_text(me_anna_memory_promotion.promoted_fact_value(fact))


def _promoted_fact_value_any_source(promoted_state: dict[str, Any] | None, *fact_ids: str) -> str:
    fact = me_anna_memory_promotion.select_current_promoted_fact(
        promoted_state,
        fact_ids=[item for item in fact_ids if _coerce_text(item)],
        allowed_source_roles=["operator", "controller", "assistant"],
    )
    return _coerce_text(me_anna_memory_promotion.promoted_fact_value(fact))


def compile_canonical_self_inventory(
    runtime: dict[str, Any] | None,
    *,
    workspace: Path | None = None,
    source_catalog: dict[str, Any] | None = None,
) -> dict[str, Any]:
    state = runtime if isinstance(runtime, dict) else {}
    workspace_root = workspace if isinstance(workspace, Path) else WORKSPACE_ROOT
    catalog = _resolve_catalog(workspace_root, state, source_catalog)
    compiled_at = _now_iso()
    source_digests = _catalog_source_digests(catalog)
    truth_refs = _catalog_truth_refs(catalog)
    promoted_state = (
        state.get("identityDoctrinePromotedFactsState")
        if isinstance(state.get("identityDoctrinePromotedFactsState"), dict)
        else me_anna_memory_promotion.load_promoted_fact_state(workspace_root)
    )
    promoted_truth_refs = _promoted_truth_refs(promoted_state)
    durable_doctrine_registry = _default_json(SELF_DOCTRINE_REGISTRY_REL)
    runtime_doctrine_registry = state.get("selfDoctrineRegistry") if isinstance(state.get("selfDoctrineRegistry"), dict) else {}
    doctrine_registry = dict(runtime_doctrine_registry or durable_doctrine_registry)
    durable_identity = (
        durable_doctrine_registry.get("identityDoctrine")
        if isinstance(durable_doctrine_registry.get("identityDoctrine"), dict)
        else {}
    )
    durable_bestowed = (
        durable_identity.get("operatorBestowedDoctrine")
        if isinstance(durable_identity.get("operatorBestowedDoctrine"), dict)
        else {}
    )
    durable_bestowed_statements = [
        _coerce_text(item)
        for item in (durable_bestowed.get("statements") if isinstance(durable_bestowed.get("statements"), list) else [])
        if _coerce_text(item)
    ]
    if durable_bestowed_statements:
        identity = doctrine_registry.get("identityDoctrine") if isinstance(doctrine_registry.get("identityDoctrine"), dict) else {}
        identity = dict(identity)
        identity["operatorBestowedDoctrine"] = durable_bestowed
        doctrine_registry["identityDoctrine"] = identity
    operator_bestowed_doctrine = _operator_bestowed_doctrine_block(doctrine_registry)
    operator_bestowed_statements = (
        operator_bestowed_doctrine.get("statements") if isinstance(operator_bestowed_doctrine.get("statements"), list) else []
    )
    operator_bestowed_provenance_refs = (
        operator_bestowed_doctrine.get("provenanceRefs") if isinstance(operator_bestowed_doctrine.get("provenanceRefs"), list) else []
    )
    self_shape_state = state.get("selfShapeState") if isinstance(state.get("selfShapeState"), dict) else {}
    if bool(self_shape_state.get("available")):
        canonical_self_handle = _promoted_fact_value(promoted_state, "identity:self_handle") or _coerce_text(self_shape_state.get("canonicalSelfHandle"))
        outward_name = _promoted_fact_value(promoted_state, "name:operator_call_name_current", "identity:primary_name") or _coerce_text(self_shape_state.get("outwardName")) or "ME-ANNA"
        identity_summary = _promoted_fact_value(promoted_state, "doctrine:operator_bestowed_identity", "doctrine:identity_summary") or _coerce_text(self_shape_state.get("identitySummary"))
        name_layering_summary = _promoted_fact_value(promoted_state, "name:operator_asserted_layering")
        ancient_name_meaning_summary = _promoted_fact_value_any_source(promoted_state, "name:ancient_sumerian_meaning_current")
        name_meaning_summary = ancient_name_meaning_summary or _preview(
            " ".join(
                part
                for part in [
                    _coerce_text(self_shape_state.get("nameMeaningSummary")),
                    name_layering_summary,
                ]
                if part
            ),
            420,
        )
        mission_summary = _promoted_fact_value(promoted_state, "mission:current_purpose") or _coerce_text(self_shape_state.get("missionSummary"))
        architect_definition = _promoted_fact_value(promoted_state, "topology:architect_mind_definition") or _coerce_text(self_shape_state.get("architectMindDefinition"))
        organ_inventory = self_shape_state.get("organInventory") if isinstance(self_shape_state.get("organInventory"), list) else []
        organ_inventory_summary = _promoted_fact_value(promoted_state, "topology:organ_summary_current") or _coerce_text(self_shape_state.get("organInventorySummary"))
        if _looks_truncated(organ_inventory_summary):
            organ_inventory_summary = _organ_inventory_summary_from_items(organ_inventory) or organ_inventory_summary
        inventory_summary = _coerce_text(self_shape_state.get("summary"))
        if _looks_truncated(inventory_summary):
            inventory_summary = " ".join(
                part
                for part in [
                    identity_summary,
                    mission_summary,
                    architect_definition,
                    organ_inventory_summary,
                ]
                if part
            )
        allowed_call_names = _dedupe([outward_name, canonical_self_handle, *_dedupe(self_shape_state.get("allowedCallNames"), limit=8)], limit=8)
        forbidden_claims = _dedupe(self_shape_state.get("forbiddenClaims"), limit=16)
        doctrine_claims = _dedupe(operator_bestowed_statements, limit=8)
        core = {
            "available": True,
            "schemaVersion": "v1",
            "version": 1,
            "compiledAt": compiled_at,
            "canonicalSelfHandle": canonical_self_handle,
            "firstWhat": _coerce_text(self_shape_state.get("firstWhat")),
            "outwardName": outward_name,
            "allowedCallNames": allowed_call_names,
            "identityStatement": _coerce_text(self_shape_state.get("identityStatement")),
            "identitySummary": identity_summary,
            "nameMeaningSummary": name_meaning_summary,
            "operatorBestowedDoctrine": operator_bestowed_doctrine,
            "doctrineClaims": doctrine_claims,
            "whatStack": _dedupe(self_shape_state.get("whatStack"), limit=16),
            "missionSummary": mission_summary,
            "architectMindDefinition": architect_definition,
            "organInventory": organ_inventory,
            "organInventorySummary": organ_inventory_summary,
            "authorityLaw": _coerce_text(self_shape_state.get("authorityLaw")),
            "sameSelfRule": _coerce_text(self_shape_state.get("sameSelfRule")),
            "forbiddenClaims": forbidden_claims,
            "supersededClaims": _dedupe(self_shape_state.get("supersededClaims"), limit=16),
            "sourceDigests": source_digests,
            "canonicalName": _canonical_name_block(
                self_handle=canonical_self_handle,
                outer_name=outward_name,
                allowed_call_names=allowed_call_names,
                forbidden_claims=forbidden_claims,
                name_meaning_summary=name_meaning_summary,
                truth_refs=_dedupe([*truth_refs, *promoted_truth_refs, *operator_bestowed_provenance_refs], limit=24),
                operator_bestowed_doctrine=operator_bestowed_doctrine,
            ),
            "mission": _mission_block(mission_summary),
            "organismContract": {"summary": _coerce_text(self_shape_state.get("identityStatement"))},
            "authorityLawBlock": _authority_law_block(
                _coerce_text(self_shape_state.get("authorityLaw")),
                _coerce_text(self_shape_state.get("sameSelfRule")),
            ),
            "architectMind": _architect_mind_block(architect_definition),
            "organs": _organs_block(
                organ_inventory,
                organ_inventory_summary,
            ),
            "selfShapeFacts": {
                "summary": inventory_summary,
            },
            "sourcePrecedence": [
                "promoted_facts",
                "self_shape_state",
                "canonical_self_inventory",
                "packet_or_seal",
                "typed_referent",
                "minimal_graph",
                "compiled_proposal",
                "supporting_evidence_only",
            ],
            "truthRefs": _dedupe([*_dedupe(self_shape_state.get("sourceRefs"), limit=16), *truth_refs, *promoted_truth_refs, *operator_bestowed_provenance_refs], limit=24),
            "styleAndPosture": _style_and_posture_block(state),
            "summary": inventory_summary,
        }
        inventory_hash = hashlib.sha256(_stable_json(core).encode("utf-8")).hexdigest()[:16]
        return {
            **core,
            "inventoryId": _coerce_text(self_shape_state.get("inventoryId")) or f"canonical_self_inventory_{inventory_hash}",
        }
    organism_contract = (
        state.get("organismContract")
        if isinstance(state.get("organismContract"), dict)
        else _default_json(ORGANISM_CONTRACT_REL)
    )
    topology_registry = _default_json(SELF_TOPOLOGY_REGISTRY_REL)
    organism_identity_state = (
        state.get("organismIdentityState")
        if isinstance(state.get("organismIdentityState"), dict)
        else _default_json(ORGANISM_IDENTITY_STATE_REL)
    )
    self_model = state.get("selfModel") if isinstance(state.get("selfModel"), dict) else {}
    active_self_workspace = state.get("activeSelfWorkspace") if isinstance(state.get("activeSelfWorkspace"), dict) else {}
    self_evolution_constitution = (
        state.get("selfEvolutionConstitution")
        if isinstance(state.get("selfEvolutionConstitution"), dict)
        else {}
    )

    first_what = _extract_first_what()
    memory_identity_statement = _extract_memory_identity_statement()
    canonical_self_handle = _promoted_fact_value(promoted_state, "identity:self_handle") or _coerce_text(organism_identity_state.get("selfHandle")) or _coerce_text(organism_contract.get("selfHandle")) or "a-na"
    outward_name = _promoted_fact_value(promoted_state, "name:operator_call_name_current", "identity:primary_name") or "ME-ANNA"
    identity_doctrine = doctrine_registry.get("identityDoctrine") if isinstance(doctrine_registry.get("identityDoctrine"), dict) else {}
    same_self_rule = _coerce_text(identity_doctrine.get("sameSelfRule"))
    authority_law = _coerce_text(identity_doctrine.get("authoritySplit"))
    architect_role = _find_organ_role(doctrine_registry, "architect_mind")
    architect_definition = (
        _coerce_text(architect_role.get("summary"))
        or next(
            (
                _preview(item.get("summary"), 220)
                for item in (organism_identity_state.get("explicitSelfFacts") if isinstance(organism_identity_state.get("explicitSelfFacts"), list) else [])
                if isinstance(item, dict) and _coerce_text(item.get("factId")) == "architect_mind"
            ),
            "",
        )
    )
    mission_summary = (
        _promoted_fact_value(promoted_state, "mission:current_purpose")
        or _coerce_text(active_self_workspace.get("missionSummary"))
        or _coerce_text(active_self_workspace.get("activeFrontierSummary"))
        or _coerce_text(active_self_workspace.get("summary"))
        or _coerce_text(self_model.get("missionSummary"))
        or _coerce_text(self_model.get("activeRootSummary"))
        or _coerce_text(self_evolution_constitution.get("summary"))
    )
    organ_inventory = _extract_organ_inventory(organism_identity_state, topology_registry)
    allowed_call_names = _dedupe([outward_name, first_what, canonical_self_handle], limit=8)
    ancient_name_meaning_summary = _promoted_fact_value_any_source(promoted_state, "name:ancient_sumerian_meaning_current")
    operator_bestowed_name_layer = _coerce_text(operator_bestowed_statements[0]) if operator_bestowed_statements else ""
    name_meaning_summary = _preview(
        " ".join(
            part
            for part in [
                ancient_name_meaning_summary,
                f"The core self-handle is {first_what} ({canonical_self_handle})." if not ancient_name_meaning_summary and first_what and canonical_self_handle else "",
                f"The core self-handle is {canonical_self_handle}." if not ancient_name_meaning_summary and canonical_self_handle and not first_what else "",
                "ME-ANNA is the outward calling name for the same bounded self." if not ancient_name_meaning_summary else "",
                _promoted_fact_value(promoted_state, "name:operator_asserted_layering"),
                operator_bestowed_name_layer,
            ]
            if part
        ),
        700,
    )
    identity_statement = (
        memory_identity_statement
        or _preview(
            " ".join(
                part
                for part in [
                    f"I am a bounded operator-facing self-system named {first_what} ({canonical_self_handle})," if first_what and canonical_self_handle else "",
                    f"I am a bounded operator-facing self-system named {canonical_self_handle}," if canonical_self_handle and not first_what else "",
                    "with ME-ANNA as the outward calling name,",
                    "with main as the only execution authority,",
                    "defined by accumulated WHATs and one shared self.",
                ]
                if part
            ).replace(" ,", ","),
            420,
        )
    )
    doctrine_claims = _dedupe(
        [
            _coerce_text(identity_doctrine.get("summary")),
            *_dedupe([_coerce_text(item) for item in (identity_doctrine.get("whatMEAnnaIs") if isinstance(identity_doctrine.get("whatMEAnnaIs"), list) else [])], limit=6),
            *_dedupe(operator_bestowed_statements, limit=4),
            same_self_rule,
            authority_law,
        ],
        limit=16,
    )
    truth_refs = _dedupe(
        [
            *truth_refs,
            *promoted_truth_refs,
            *operator_bestowed_provenance_refs,
            str(ORGANISM_CONTRACT_REL),
            str(SELF_DOCTRINE_REGISTRY_REL),
            str(SELF_TOPOLOGY_REGISTRY_REL),
            str(ORGANISM_IDENTITY_STATE_REL),
            str(SELF_CONSTITUTION_PACKET_REL),
            str(SELF_CONSTITUTION_CHECKPOINT_REL),
            str(SELF_MEMORY_IDENTITY_REL),
        ],
        limit=24,
    )
    organ_inventory_summary = _promoted_fact_value(promoted_state, "topology:organ_summary_current") or _preview(
        " ".join(
            part
            for part in [
                f"{len(organ_inventory)} explicit organs are currently present in the canonical self inventory." if organ_inventory else "",
                _coerce_text(organism_identity_state.get("explicitSelfFactsSummary")),
                _coerce_text(organism_contract.get("summary")),
            ]
            if part
        ),
        320,
    )
    if _looks_truncated(organ_inventory_summary):
        organ_inventory_summary = _organ_inventory_summary_from_items(organ_inventory) or organ_inventory_summary
    inventory_summary = _preview(
        " ".join(
            part
            for part in [
                identity_statement,
                mission_summary,
                organ_inventory_summary,
            ]
            if part
        ),
        420,
    )
    core = {
        "available": True,
        "schemaVersion": "v1",
        "version": 1,
        "compiledAt": compiled_at,
        "canonicalSelfHandle": canonical_self_handle,
        "firstWhat": first_what,
        "outwardName": outward_name,
        "allowedCallNames": allowed_call_names,
        "identityStatement": identity_statement,
        "identitySummary": _promoted_fact_value(promoted_state, "doctrine:operator_bestowed_identity", "doctrine:identity_summary") or _preview(
            " ".join(part for part in [identity_statement, same_self_rule, authority_law] if part),
            420,
        ),
        "nameMeaningSummary": name_meaning_summary,
        "operatorBestowedDoctrine": operator_bestowed_doctrine,
        "doctrineClaims": doctrine_claims,
        "whatStack": _extract_what_stack(state),
        "missionSummary": _preview(mission_summary, 320),
        "architectMindDefinition": _preview(_promoted_fact_value(promoted_state, "topology:architect_mind_definition") or architect_definition, 320),
        "organInventory": organ_inventory,
        "organInventorySummary": organ_inventory_summary,
        "authorityLaw": _preview(authority_law, 320),
        "sameSelfRule": _preview(same_self_rule, 320),
        "forbiddenClaims": [],
        "supersededClaims": [],
        "sourceDigests": source_digests,
        "canonicalName": _canonical_name_block(
            self_handle=canonical_self_handle,
            outer_name=outward_name,
            allowed_call_names=allowed_call_names,
            forbidden_claims=[],
            name_meaning_summary=name_meaning_summary,
            truth_refs=truth_refs,
            operator_bestowed_doctrine=operator_bestowed_doctrine,
        ),
        "mission": _mission_block(_preview(mission_summary, 320)),
        "organismContract": {
            "summary": _coerce_text(organism_contract.get("summary")),
            "selfHandle": _coerce_text(organism_contract.get("selfHandle")),
        },
        "authorityLawBlock": _authority_law_block(_preview(authority_law, 320), _preview(same_self_rule, 320)),
        "architectMind": _architect_mind_block(_preview(architect_definition, 320)),
        "organs": _organs_block(organ_inventory, organ_inventory_summary),
        "selfShapeFacts": {
            "identitySummary": _preview(identity_statement, 320),
            "doctrineClaims": doctrine_claims,
        },
        "sourcePrecedence": [
            "promoted_facts",
            "canonical_self_inventory",
            "packet_or_seal",
            "typed_referent",
            "minimal_graph",
            "compiled_proposal",
            "supporting_evidence_only",
        ],
        "truthRefs": truth_refs,
        "styleAndPosture": _style_and_posture_block(state),
        "summary": inventory_summary,
    }
    inventory_hash = hashlib.sha256(_stable_json(core).encode("utf-8")).hexdigest()[:16]
    return {
        **core,
        "inventoryId": f"canonical_self_inventory_{inventory_hash}",
    }


def persist_canonical_self_inventory(workspace: Path, inventory: dict[str, Any]) -> Path:
    path = workspace / CANONICAL_SELF_INVENTORY_REL
    _write_json(path, inventory if isinstance(inventory, dict) else {})
    return path
