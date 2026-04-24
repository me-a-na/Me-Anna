from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import me_anna_memory_promotion


CURRENT_OPERATOR_CONTEXT_INVENTORY_REL = (
    Path("brain") / "_state" / "lifecycle" / "current-operator-context-inventory.json"
)
OPERATOR_MEMORY_WRITE_STATE_REL = (
    Path("brain") / "_state" / "lifecycle" / "operator-memory-write-state.json"
)
OPERATOR_DIRECTIVES_STATE_REL = (
    Path("brain") / "_state" / "lifecycle" / "operator-directives-state.json"
)
RUNTIME_POLICY_OVERRIDES_STATE_REL = (
    Path("brain") / "_state" / "lifecycle" / "runtime-policy-overrides-state.json"
)
OPERATOR_RECIPROCITY_STATE_REL = (
    Path("brain") / "_state" / "lifecycle" / "operator-reciprocity-state.json"
)
CONTINUITY_STATE_REL = Path("brain") / "_state" / "lifecycle" / "continuity-state.json"


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, limit: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip() + "..."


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


def read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def now_iso() -> str:
    return me_anna_memory_promotion.now_iso()


def stable_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def _hash_id(prefix: str, payload: Any) -> str:
    return prefix + "_" + hashlib.sha1(stable_json(payload).encode("utf-8")).hexdigest()[:16]


def _promoted_slot(
    promoted_state: dict[str, Any] | None,
    slot: str,
    *,
    allowed_source_roles: list[str] | None = None,
) -> dict[str, Any]:
    return me_anna_memory_promotion.select_current_promoted_fact(
        promoted_state,
        promotion_slots=[slot],
        allowed_source_roles=allowed_source_roles,
    )


def _truth_refs_from_fact(fact: dict[str, Any] | None) -> list[str]:
    item = fact if isinstance(fact, dict) else {}
    return dedupe_strings(
        item.get("truthRefs") if isinstance(item.get("truthRefs"), list) else [],
        16,
    )


def _context_entry(
    *,
    label: str,
    summary: str,
    fact: dict[str, Any] | None,
    source_role_fallback: str,
    source_class_fallback: str,
    truth_refs_fallback: list[str],
) -> dict[str, Any]:
    item = fact if isinstance(fact, dict) else {}
    fact_id = coerce_text(item.get("factId"))
    summary_limit = 1200 if label in {"pending_operator_directive", "active_operator_directives", "runtime_policy_override"} else 320
    return {
        "available": bool(summary),
        "label": label,
        "currentSummary": normalize_preview(summary, summary_limit),
        "supportingFactIds": [fact_id] if fact_id else [],
        "sourceClass": coerce_text(item.get("sourceClass")) or source_class_fallback,
        "sourceSpeakerRole": coerce_text(item.get("sourceSpeakerRole")) or source_role_fallback,
        "sourceObservedAt": coerce_text(item.get("sourceObservedAt")),
        "truthRefs": _truth_refs_from_fact(item) or dedupe_strings(truth_refs_fallback, 16),
    }


def _meaningful_text(text: Any, *, disallow_exact: list[str] | None = None) -> str:
    preview = normalize_preview(text, 320)
    lowered = preview.lower()
    for item in (disallow_exact if isinstance(disallow_exact, list) else []):
        marker = coerce_text(item).lower()
        if marker and lowered == marker:
            return ""
    return preview


def compile_current_operator_context_inventory(
    runtime: dict[str, Any] | None,
    *,
    workspace: Path | None = None,
    promoted_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    state = runtime if isinstance(runtime, dict) else {}
    workspace_root = workspace if isinstance(workspace, Path) else None
    promoted = (
        promoted_state
        if isinstance(promoted_state, dict)
        else state.get("identityDoctrinePromotedFactsState")
        if isinstance(state.get("identityDoctrinePromotedFactsState"), dict)
        else me_anna_memory_promotion.load_promoted_fact_state(workspace_root)
        if isinstance(workspace_root, Path)
        else {}
    )
    relationship_fact = _promoted_slot(promoted, "relationship:operator_current")
    pending_fact = _promoted_slot(promoted, "directive:pending_operator_current", allowed_source_roles=["operator", "controller"])
    active_fact = _promoted_slot(promoted, "directive:active_summary_current", allowed_source_roles=["operator", "controller"])
    runtime_policy_fact = _promoted_slot(promoted, "directive:runtime_policy_summary_current", allowed_source_roles=["controller", "operator"])

    relationship_state = state.get("operatorRelationshipState") if isinstance(state.get("operatorRelationshipState"), dict) else {}
    directives_state = state.get("operatorDirectivesState") if isinstance(state.get("operatorDirectivesState"), dict) else {}
    runtime_policy_state = state.get("runtimePolicyOverridesState") if isinstance(state.get("runtimePolicyOverridesState"), dict) else {}

    relationship_summary = (
        me_anna_memory_promotion.promoted_fact_value(relationship_fact)
        or _meaningful_text(
            relationship_state.get("summary"),
            disallow_exact=[
                "Relationship posture is currently unknown.",
                "Operator relationship posture is unknown.",
            ],
        )
    )
    pending_summary = (
        me_anna_memory_promotion.promoted_fact_value(pending_fact)
        or _meaningful_text(
            ((directives_state.get("pendingDirective") or {}) if isinstance(directives_state.get("pendingDirective"), dict) else {}).get("canonicalRestatement")
            or ((directives_state.get("pendingDirective") or {}) if isinstance(directives_state.get("pendingDirective"), dict) else {}).get("summary")
        )
    )
    active_summary = (
        me_anna_memory_promotion.promoted_fact_value(active_fact)
        or _meaningful_text(
            directives_state.get("summary"),
            disallow_exact=["No operator directives are currently active."],
        )
    )
    runtime_policy_summary = (
        me_anna_memory_promotion.promoted_fact_value(runtime_policy_fact)
        or _meaningful_text(
            runtime_policy_state.get("summary"),
            disallow_exact=["No controller-owned runtime policy overrides are currently active."],
        )
    )

    operator_relationship = _context_entry(
        label="operator_relationship",
        summary=relationship_summary,
        fact=relationship_fact,
        source_role_fallback="controller",
        source_class_fallback="operator_relationship_state",
        truth_refs_fallback=[str(OPERATOR_RECIPROCITY_STATE_REL), str(CONTINUITY_STATE_REL)],
    )
    directives = {
        "pendingCurrent": [
            _context_entry(
                label="pending_operator_directive",
                summary=pending_summary,
                fact=pending_fact,
                source_role_fallback="operator",
                source_class_fallback="operator_directives_state",
                truth_refs_fallback=[str(OPERATOR_DIRECTIVES_STATE_REL)],
            )
        ]
        if pending_summary
        else [],
        "activeSummaryCurrent": [
            _context_entry(
                label="active_operator_directives",
                summary=active_summary,
                fact=active_fact,
                source_role_fallback="operator",
                source_class_fallback="operator_directives_state",
                truth_refs_fallback=[str(OPERATOR_DIRECTIVES_STATE_REL)],
            )
        ]
        if active_summary
        else [],
        "runtimePolicySummaryCurrent": [
            _context_entry(
                label="runtime_policy_override",
                summary=runtime_policy_summary,
                fact=runtime_policy_fact,
                source_role_fallback="controller",
                source_class_fallback="runtime_policy_overrides_state",
                truth_refs_fallback=[str(RUNTIME_POLICY_OVERRIDES_STATE_REL)],
            )
        ]
        if runtime_policy_summary
        else [],
    }
    payload = {
        "version": 1,
        "operatorRelationship": operator_relationship,
        "directives": directives,
        "sourceDigests": {
            "promotedFactsStateRef": coerce_text((promoted or {}).get("statePath")) or str(me_anna_memory_promotion.PROMOTED_FACT_STATE_REL),
            "operatorDirectivesStateRef": str(OPERATOR_DIRECTIVES_STATE_REL),
            "runtimePolicyOverridesStateRef": str(RUNTIME_POLICY_OVERRIDES_STATE_REL),
            "operatorMemoryWriteStateRef": str(OPERATOR_MEMORY_WRITE_STATE_REL),
        },
    }
    context_inventory_id = _hash_id("current_operator_context_inventory", payload)
    out = {
        "available": bool(
            operator_relationship.get("available")
            or directives["pendingCurrent"]
            or directives["activeSummaryCurrent"]
            or directives["runtimePolicySummaryCurrent"]
        ),
        "kind": "me_anna_current_operator_context_inventory_v1",
        "contextInventoryId": context_inventory_id,
        "version": 1,
        "compiledAt": now_iso(),
        "operatorRelationship": operator_relationship,
        "directives": directives,
        "sourceDigests": payload["sourceDigests"],
        "sourcePrecedence": {
            "operatorRelationship": [
                "promoted_facts",
                "operator_sovereign_memory_write_state",
                "episodic_archive",
                "operator_relationship_state",
            ],
            "directives": [
                "promoted_facts",
                "operator_sovereign_memory_write_state",
                "runtime_policy_state",
                "operator_directives_state",
            ],
        },
        "summary": normalize_preview(
            " / ".join(
                part
                for part in [
                    operator_relationship.get("currentSummary"),
                    directives["pendingCurrent"][0].get("currentSummary") if directives["pendingCurrent"] else "",
                    directives["activeSummaryCurrent"][0].get("currentSummary") if directives["activeSummaryCurrent"] else "",
                    directives["runtimePolicySummaryCurrent"][0].get("currentSummary") if directives["runtimePolicySummaryCurrent"] else "",
                ]
                if part
            ),
            320,
        ),
        "statePath": str(CURRENT_OPERATOR_CONTEXT_INVENTORY_REL),
    }
    return out


def persist_current_operator_context_inventory(
    workspace: Path,
    inventory: dict[str, Any],
) -> Path:
    target = workspace / CURRENT_OPERATOR_CONTEXT_INVENTORY_REL
    write_json(target, inventory if isinstance(inventory, dict) else {})
    return target
