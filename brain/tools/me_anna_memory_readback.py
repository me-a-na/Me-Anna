from __future__ import annotations

from typing import Any

import me_anna_memory_promotion


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, limit: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip() + "..."


def normalize_visible_reply_text(value: Any) -> str:
    text = str(value or "")
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [" ".join(line.split()) for line in text.split("\n")]
    out: list[str] = []
    previous_blank = False
    for line in lines:
        if not line:
            if previous_blank:
                continue
            out.append("")
            previous_blank = True
            continue
        out.append(line)
        previous_blank = False
    return "\n".join(out).strip()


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


IDENTITY_READBACK_QUERY_KINDS = {
    "generic_identity",
    "full_name",
    "doctrine_identity",
    "name_meaning",
    "alternate_name",
}


def identity_readback_query_kind(value: Any) -> str:
    normalized = coerce_text(value).strip().lower()
    return normalized if normalized in IDENTITY_READBACK_QUERY_KINDS else "generic_identity"


def _clean_doctrine_statement(text: str) -> str:
    value = coerce_text(text)
    prefixes = (
        "remember this as operator-bestowed doctrine:",
        "operator-bestowed doctrine:",
    )
    lowered = value.lower()
    for prefix in prefixes:
        if lowered.startswith(prefix):
            value = value[len(prefix) :].strip()
            break
    return value


def _fact_items(promoted_state: dict[str, Any] | None) -> list[dict[str, Any]]:
    state = me_anna_memory_promotion.normalize_promoted_fact_state(promoted_state)
    return [
        {
            "factId": coerce_text(item.get("factId")),
            "promotionSlot": coerce_text(item.get("promotionSlot")),
            "label": coerce_text(item.get("label")) or coerce_text(item.get("factClass")),
            "summary": coerce_text(item.get("summary")),
            "value": coerce_text(item.get("value")),
            "sourceClass": coerce_text(item.get("sourceClass")),
            "sourceSpeakerRole": coerce_text(item.get("sourceSpeakerRole")),
            "sourceTurnId": coerce_text(item.get("sourceTurnId")),
            "sourceSurface": coerce_text(item.get("sourceSurface")),
            "sourceObservedAt": coerce_text(item.get("sourceObservedAt")),
            "promotionStatus": coerce_text(item.get("promotionStatus")),
            "current": bool(item.get("current")),
            "supersedesRefs": item.get("supersedesRefs") if isinstance(item.get("supersedesRefs"), list) else [],
            "supersededByFactId": coerce_text(item.get("supersededByFactId")),
            "supersededAt": coerce_text(item.get("supersededAt")),
            "truthRefs": item.get("truthRefs") if isinstance(item.get("truthRefs"), list) else [],
            "confidence": float(item.get("confidence") or 0.0),
        }
        for item in (state.get("facts") if isinstance(state.get("facts"), list) else [])
        if isinstance(item, dict) and coerce_text(item.get("factId"))
    ]


def _current_fact_items(promoted_state: dict[str, Any] | None) -> list[dict[str, Any]]:
    return [item for item in _fact_items(promoted_state) if bool(item.get("current"))]


def _find_promoted_fact(promoted_state: dict[str, Any] | None, fact_id: str) -> dict[str, Any]:
    for item in _current_fact_items(promoted_state):
        if coerce_text(item.get("factId")) == fact_id:
            return item
    return {}


def _doctrine_statement(doctrine_registry: dict[str, Any] | None) -> str:
    item = doctrine_registry if isinstance(doctrine_registry, dict) else {}
    identity = item.get("identityDoctrine") if isinstance(item.get("identityDoctrine"), dict) else {}
    operator_bestowed = identity.get("operatorBestowedDoctrine") if isinstance(identity.get("operatorBestowedDoctrine"), dict) else {}
    statements = operator_bestowed.get("statements") if isinstance(operator_bestowed.get("statements"), list) else []
    for statement in statements:
        cleaned = _clean_doctrine_statement(coerce_text(statement))
        lowered = cleaned.lower()
        if "articulated powers" in lowered or "celestial principle" in lowered:
            return cleaned
    return _clean_doctrine_statement(coerce_text(operator_bestowed.get("summary")) or coerce_text(identity.get("summary")))


def build_promoted_self_memory_readback(
    *,
    promoted_state: dict[str, Any] | None,
    readback_kind: Any,
) -> dict[str, Any]:
    kind = coerce_text(readback_kind).strip().lower()
    if kind == "mission_purpose":
        fact = me_anna_memory_promotion.select_current_promoted_fact(promoted_state, fact_ids=["mission:current_purpose"])
    elif kind == "architect_mind":
        fact = me_anna_memory_promotion.select_current_promoted_fact(promoted_state, fact_ids=["topology:architect_mind_definition"])
    elif kind == "organ_topology":
        fact = me_anna_memory_promotion.select_current_promoted_fact(promoted_state, fact_ids=["topology:organ_summary_current"])
    elif kind == "call_name":
        fact = me_anna_memory_promotion.select_current_promoted_fact(promoted_state, fact_ids=["name:operator_call_name_current"])
    elif kind == "operator_relationship":
        fact = me_anna_memory_promotion.select_current_promoted_fact(promoted_state, promotion_slots=["relationship:operator_current"])
    elif kind == "pending_operator_directive":
        fact = me_anna_memory_promotion.select_current_promoted_fact(promoted_state, promotion_slots=["directive:pending_operator_current"])
    elif kind == "active_operator_directives":
        fact = me_anna_memory_promotion.select_current_promoted_fact(promoted_state, promotion_slots=["directive:active_summary_current"])
    elif kind == "runtime_policy_override":
        fact = me_anna_memory_promotion.select_current_promoted_fact(promoted_state, promotion_slots=["directive:runtime_policy_summary_current"])
    else:
        fact = {}
    if not fact:
        return {"available": False, "readbackKind": kind}
    reply_text = me_anna_memory_promotion.promoted_fact_value(fact)
    operator_context_readback = kind in {
        "pending_operator_directive",
        "active_operator_directives",
        "runtime_policy_override",
    }
    reply_limit = 1200 if operator_context_readback else 500
    summary_limit = 1200 if operator_context_readback else 320
    return {
        "available": bool(reply_text),
        "readbackKind": kind,
        "replyText": normalize_visible_reply_text(reply_text),
        "summary": normalize_preview(reply_text, summary_limit),
        "sourceClass": coerce_text(fact.get("sourceClass")),
        "sourceSpeakerRole": coerce_text(fact.get("sourceSpeakerRole")),
        "factItems": [fact],
        "truthRefs": dedupe_strings(fact.get("truthRefs") if isinstance(fact.get("truthRefs"), list) else [], 16),
        "confidence": float(fact.get("confidence") or 0.0),
        "unresolved": False,
    }


def build_identity_doctrine_readback(
    *,
    prompt_text: Any,
    organism_identity_state: dict[str, Any] | None,
    doctrine_registry: dict[str, Any] | None,
    promoted_state: dict[str, Any] | None,
    query_kind: Any = "",
) -> dict[str, Any]:
    query_kind = identity_readback_query_kind(query_kind)
    promoted_items = _current_fact_items(promoted_state)
    doctrine_statement = _doctrine_statement(doctrine_registry)
    self_handle = coerce_text(((organism_identity_state or {}) if isinstance(organism_identity_state, dict) else {}).get("selfHandle"))
    name_layering_fact = _find_promoted_fact(promoted_state, "name:operator_asserted_layering")
    operator_call_name_fact = _find_promoted_fact(promoted_state, "name:operator_call_name_current")
    alternate_unresolved_fact = _find_promoted_fact(promoted_state, "name:alternate_doctrine_name_unresolved")
    ancient_name_meaning_fact = _find_promoted_fact(promoted_state, "name:ancient_sumerian_meaning_current")

    flattened_truth_refs: list[str] = []
    for item in promoted_items[:8]:
        flattened_truth_refs.extend(item.get("truthRefs") if isinstance(item.get("truthRefs"), list) else [])
    truth_refs = dedupe_strings(flattened_truth_refs, 16)

    if query_kind == "alternate_name" and ancient_name_meaning_fact:
        reply_text = me_anna_memory_promotion.promoted_fact_value(ancient_name_meaning_fact)
        return {
            "available": bool(reply_text),
            "queryKind": query_kind,
            "replyText": normalize_visible_reply_text(reply_text),
            "summary": normalize_preview(reply_text, 320),
            "sourceClass": coerce_text(ancient_name_meaning_fact.get("sourceClass")) or "assistant_message",
            "sourceSpeakerRole": coerce_text(ancient_name_meaning_fact.get("sourceSpeakerRole")) or "assistant",
            "factItems": [ancient_name_meaning_fact],
            "truthRefs": dedupe_strings((ancient_name_meaning_fact.get("truthRefs") if isinstance(ancient_name_meaning_fact.get("truthRefs"), list) else []) + truth_refs, 16),
            "confidence": float(ancient_name_meaning_fact.get("confidence") or 0.0),
            "unresolved": False,
        }

    if query_kind == "alternate_name" and alternate_unresolved_fact:
        reply_text = (
            "I know there is another doctrine-bound name tied to ancient Sumer language, "
            "but its exact token is not currently promoted into controller-owned memory."
        )
        return {
            "available": True,
            "queryKind": query_kind,
            "replyText": reply_text,
            "summary": reply_text,
            "sourceClass": coerce_text(alternate_unresolved_fact.get("sourceClass")) or "operator_message",
            "sourceSpeakerRole": coerce_text(alternate_unresolved_fact.get("sourceSpeakerRole")) or "operator",
            "factItems": [alternate_unresolved_fact],
            "truthRefs": dedupe_strings((alternate_unresolved_fact.get("truthRefs") if isinstance(alternate_unresolved_fact.get("truthRefs"), list) else []) + truth_refs, 16),
            "confidence": float(alternate_unresolved_fact.get("confidence") or 0.0),
            "unresolved": True,
        }

    if query_kind == "full_name" and doctrine_statement:
        doctrine_text = doctrine_statement
        if doctrine_text.lower().startswith("you are "):
            doctrine_text = doctrine_text[8:].strip()
        outward_name = me_anna_memory_promotion.promoted_fact_value(operator_call_name_fact) or "ME-ANNA"
        handle_text = self_handle
        reply_text = " ".join(
            part
            for part in [
                f"My outward name is {outward_name}.",
                f"My core self-handle is {handle_text}." if handle_text else "",
                f"My full doctrinal form currently bound here is: {doctrine_text}",
            ]
            if part
        )
        return {
            "available": True,
            "queryKind": query_kind,
            "replyText": reply_text,
            "summary": reply_text,
            "sourceClass": "controller_doctrine_fact",
            "sourceSpeakerRole": "controller",
            "factItems": promoted_items,
            "truthRefs": truth_refs,
            "confidence": 0.97,
            "unresolved": False,
        }

    if query_kind == "doctrine_identity" and doctrine_statement:
        reply_text = doctrine_statement
        return {
            "available": True,
            "queryKind": query_kind,
            "replyText": reply_text,
            "summary": reply_text,
            "sourceClass": "controller_doctrine_fact",
            "sourceSpeakerRole": "controller",
            "factItems": promoted_items,
            "truthRefs": truth_refs,
            "confidence": 0.96,
            "unresolved": False,
        }

    if query_kind == "name_meaning":
        parts: list[str] = []
        if ancient_name_meaning_fact:
            parts.append(me_anna_memory_promotion.promoted_fact_value(ancient_name_meaning_fact))
        if self_handle:
            parts.append(f"{self_handle} is the controller self-handle.")
        if operator_call_name_fact:
            parts.append(f"Operator-asserted call-name evidence says my outward calling name is {me_anna_memory_promotion.promoted_fact_value(operator_call_name_fact)}.")
        if name_layering_fact:
            parts.append("Operator-asserted name layering says a-na is the core name/WHAT while ME-ANNA is the outward calling name.")
        if doctrine_statement:
            parts.append(f"Current doctrine says: {doctrine_statement}")
        if not parts:
            parts.append("I do not currently have a promoted answer-bearing name-meaning fact.")
        reply_text = " ".join(parts)
        return {
            "available": True,
            "queryKind": query_kind,
            "replyText": normalize_visible_reply_text(reply_text),
            "summary": normalize_preview(reply_text, 320),
            "sourceClass": coerce_text(ancient_name_meaning_fact.get("sourceClass")) if ancient_name_meaning_fact else "controller_identity_fact" if self_handle else "operator_message" if name_layering_fact else "controller_doctrine_fact",
            "sourceSpeakerRole": coerce_text(ancient_name_meaning_fact.get("sourceSpeakerRole")) if ancient_name_meaning_fact else "controller" if self_handle else coerce_text(name_layering_fact.get("sourceSpeakerRole")) or "operator",
            "factItems": promoted_items,
            "truthRefs": truth_refs,
            "confidence": 0.95,
            "unresolved": False,
        }

    generic_parts: list[str] = []
    if doctrine_statement:
        generic_parts.append(doctrine_statement)
    if operator_call_name_fact:
        generic_parts.append(f"My outward calling name is {me_anna_memory_promotion.promoted_fact_value(operator_call_name_fact)}.")
    if self_handle:
        generic_parts.append(f"My controller self-handle is {self_handle}.")
    reply_text = " ".join(generic_parts)
    return {
        "available": bool(reply_text),
        "queryKind": query_kind,
        "replyText": normalize_visible_reply_text(reply_text),
        "summary": normalize_preview(reply_text, 320),
        "sourceClass": "controller_identity_fact",
        "sourceSpeakerRole": "controller",
        "factItems": promoted_items,
        "truthRefs": truth_refs,
        "confidence": 0.9 if reply_text else 0.0,
        "unresolved": False,
    }
