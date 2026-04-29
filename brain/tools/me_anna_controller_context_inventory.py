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
RELATIONSHIP_POSTURE_REVIEW_MINUTES = 4 * 60
RELATIONSHIP_POSTURE_TTL_MINUTES = 24 * 60


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, limit: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip() + "..."


def normalize_inline(value: Any) -> str:
    return " ".join(coerce_text(value).split())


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


def _promoted_value(fact: dict[str, Any] | None) -> str:
    return normalize_inline(me_anna_memory_promotion.promoted_fact_value(fact if isinstance(fact, dict) else {}))


def _fact_matches_summary(fact: dict[str, Any] | None, summary: Any) -> bool:
    if not isinstance(fact, dict):
        return False
    return bool(_promoted_value(fact) and _promoted_value(fact) == normalize_inline(summary))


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


def _directive_mode(item: dict[str, Any] | None) -> str:
    return coerce_text((item or {}).get("directiveMode"))


def _active_imperative_directives(directives_state: dict[str, Any]) -> list[dict[str, Any]]:
    rows = directives_state.get("activeDirectives") if isinstance(directives_state.get("activeDirectives"), list) else []
    return [
        item
        for item in rows
        if isinstance(item, dict)
        and coerce_text(item.get("status")) == "active"
        and _directive_mode(item) != "operator_preference"
        and coerce_text(item.get("domain")) != "interaction_style"
    ]


def _operator_preference_entries(directives_state: dict[str, Any]) -> list[dict[str, Any]]:
    rows = directives_state.get("operatorPreferenceEvidence") if isinstance(directives_state.get("operatorPreferenceEvidence"), list) else []
    if rows:
        return [item for item in rows if isinstance(item, dict)]
    directives = directives_state.get("directives") if isinstance(directives_state.get("directives"), list) else []
    return [
        item
        for item in directives
        if isinstance(item, dict)
        and coerce_text(item.get("domain")) == "interaction_style"
        and coerce_text(item.get("status")) == "active"
    ][:4]


def _summarize_active_imperative_directives(directives_state: dict[str, Any]) -> str:
    rows = _active_imperative_directives(directives_state)
    parts: list[str] = []
    for item in rows[:3]:
        text = coerce_text(item.get("canonicalRestatement")) or coerce_text(item.get("summary"))
        if text:
            parts.append(f"{coerce_text(item.get('domain'))}:{text}")
    return normalize_preview(" / ".join(parts), 1200)


def _relationship_posture_evidence(relationship_state: dict[str, Any], relationship_entry: dict[str, Any]) -> dict[str, Any]:
    summary = coerce_text(relationship_entry.get("currentSummary"))
    posture = coerce_text(relationship_state.get("posture") or relationship_state.get("postureClass") or relationship_state.get("relationshipPosture"))
    confidence = relationship_state.get("confidence")
    last_updated = coerce_text(relationship_state.get("lastUpdatedAt") or relationship_state.get("updatedAt") or relationship_entry.get("sourceObservedAt"))
    updated_dt = me_anna_memory_promotion.parse_iso(last_updated)
    now_dt = me_anna_memory_promotion.parse_iso(now_iso())
    age_minutes = None
    freshness_class = "unknown"
    expired = False
    review_required = True
    if updated_dt and now_dt:
        age_minutes = max(0.0, round((now_dt - updated_dt).total_seconds() / 60.0, 2))
        if age_minutes <= RELATIONSHIP_POSTURE_REVIEW_MINUTES:
            freshness_class = "fresh"
            review_required = False
        elif age_minutes <= RELATIONSHIP_POSTURE_TTL_MINUTES:
            freshness_class = "review_due"
            review_required = True
        else:
            freshness_class = "stale"
            expired = True
            review_required = True
    return {
        "available": bool(summary),
        "summary": summary,
        "postureLabel": posture,
        "confidence": confidence if isinstance(confidence, (int, float)) else None,
        "lastUpdatedAt": last_updated,
        "freshness": {
            "freshnessClass": freshness_class,
            "ageMinutes": age_minutes,
            "reviewAfterMinutes": RELATIONSHIP_POSTURE_REVIEW_MINUTES,
            "ttlMinutes": RELATIONSHIP_POSTURE_TTL_MINUTES,
            "expired": expired,
            "reviewRequired": review_required,
            "evaluatedAt": now_iso(),
        },
        "decayPolicy": "do_not_use_as_ordinary_style_after_ttl_without_revalidation",
        "reviewPolicy": "revalidate_before_visible_relationship_claim_or_speech_shaping",
        "freshnessPolicy": "revalidate_before_using_as_visible_relationship_claim",
        "visibilityPolicy": "open_when_relationship_turn_or_main_requests",
        "sourceRefs": dedupe_strings(
            [
                *(
                    relationship_entry.get("truthRefs")
                    if isinstance(relationship_entry.get("truthRefs"), list)
                    else []
                ),
                str(OPERATOR_RECIPROCITY_STATE_REL),
                str(CONTINUITY_STATE_REL),
            ],
            16,
        ),
    }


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

    relationship_state_summary = _meaningful_text(
        relationship_state.get("summary"),
        disallow_exact=[
            "Relationship posture is currently unknown.",
            "Operator relationship posture is unknown.",
        ],
    )
    relationship_promoted_summary = _promoted_value(relationship_fact)
    relationship_summary = (
        relationship_state_summary
        or relationship_promoted_summary
    )
    relationship_fact_for_entry = relationship_fact if _fact_matches_summary(relationship_fact, relationship_summary) else None
    pending_summary = (
        me_anna_memory_promotion.promoted_fact_value(pending_fact)
        or _meaningful_text(
            ((directives_state.get("pendingDirective") or {}) if isinstance(directives_state.get("pendingDirective"), dict) else {}).get("canonicalRestatement")
            or ((directives_state.get("pendingDirective") or {}) if isinstance(directives_state.get("pendingDirective"), dict) else {}).get("summary")
        )
    )
    active_summary = _summarize_active_imperative_directives(directives_state)
    active_fact_for_entry = active_fact if _fact_matches_summary(active_fact, active_summary) else None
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
        fact=relationship_fact_for_entry,
        source_role_fallback="controller",
        source_class_fallback="operator_relationship_state",
        truth_refs_fallback=[str(OPERATOR_RECIPROCITY_STATE_REL), str(CONTINUITY_STATE_REL)],
    )
    posture_evidence = _relationship_posture_evidence(relationship_state, operator_relationship)
    operator_relationship["postureEvidence"] = posture_evidence
    operator_relationship["visibilityPolicy"] = posture_evidence.get("visibilityPolicy")
    operator_relationship["freshnessPolicy"] = posture_evidence.get("freshnessPolicy")
    operator_relationship["postureLabel"] = posture_evidence.get("postureLabel")
    operator_relationship["confidence"] = posture_evidence.get("confidence")
    preference_entries: list[dict[str, Any]] = []
    for item in _operator_preference_entries(directives_state):
        preference_text = coerce_text(item.get("preferenceText") or item.get("canonicalRestatement") or item.get("rawInstruction") or item.get("summary"))
        if not preference_text:
            continue
        preference_entries.append(
            {
                "available": True,
                "label": "operator_preference_evidence",
                "directiveId": coerce_text(item.get("directiveId")),
                "directiveMode": "operator_preference",
                "preferenceDomain": coerce_text(item.get("domain")) or "interaction_style",
                "subjectKey": coerce_text(item.get("subjectKey")),
                "preferenceText": preference_text,
                "currentSummary": "Operator interaction-style preference evidence is available; it is not an always-on instruction.",
                "sourceClass": "operator_directives_state",
                "sourceSpeakerRole": "operator",
                "sourceObservedAt": coerce_text(item.get("activatedAt") or item.get("createdAt")),
                "truthRefs": [str(OPERATOR_DIRECTIVES_STATE_REL)],
            }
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
                fact=active_fact_for_entry,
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
        "operatorPreferenceEvidence": preference_entries,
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
            or directives["operatorPreferenceEvidence"]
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
        "summary": " / ".join(
            part
            for part in [
                "Operator relationship posture evidence is available; open current operator context before using it visibly."
                if operator_relationship.get("available")
                else "",
                "Pending operator directive evidence is available." if directives["pendingCurrent"] else "",
                "Active imperative operator directive evidence is available." if directives["activeSummaryCurrent"] else "",
                "Operator interaction-style preference evidence is available; it is not an always-on instruction."
                if directives["operatorPreferenceEvidence"]
                else "",
                "Runtime policy override evidence is available." if directives["runtimePolicySummaryCurrent"] else "",
            ]
            if part
        ),
        "statePath": str(CURRENT_OPERATOR_CONTEXT_INVENTORY_REL),
    }
    out["summaryPreview"] = normalize_preview(out["summary"], 320)
    return out


def persist_current_operator_context_inventory(
    workspace: Path,
    inventory: dict[str, Any],
) -> Path:
    target = workspace / CURRENT_OPERATOR_CONTEXT_INVENTORY_REL
    write_json(target, inventory if isinstance(inventory, dict) else {})
    return target
