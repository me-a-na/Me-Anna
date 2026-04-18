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


def _lower_prompt(prompt_text: Any) -> str:
    return coerce_text(prompt_text).lower()


def identity_readback_query_kind(prompt_text: Any) -> str:
    lowered = _lower_prompt(prompt_text)
    if "another name" in lowered or "other name" in lowered or "ancient sumer" in lowered or "ancient sumerian" in lowered:
        return "alternate_name"
    if "full name" in lowered:
        return "full_name"
    if "celestial principle" in lowered or "articulated powers" in lowered or "who is anna" in lowered:
        return "doctrine_identity"
    if "name mean" in lowered or "me-anna mean" in lowered:
        return "name_meaning"
    return "generic_identity"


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
            "label": coerce_text(item.get("label")) or coerce_text(item.get("factClass")),
            "summary": coerce_text(item.get("summary")),
            "value": coerce_text(item.get("value")),
            "sourceClass": coerce_text(item.get("sourceClass")),
            "sourceSpeakerRole": coerce_text(item.get("sourceSpeakerRole")),
            "sourceTurnId": coerce_text(item.get("sourceTurnId")),
            "sourceSurface": coerce_text(item.get("sourceSurface")),
            "promotionStatus": coerce_text(item.get("promotionStatus")),
            "truthRefs": item.get("truthRefs") if isinstance(item.get("truthRefs"), list) else [],
            "confidence": float(item.get("confidence") or 0.0),
        }
        for item in (state.get("facts") if isinstance(state.get("facts"), list) else [])
        if isinstance(item, dict) and coerce_text(item.get("factId"))
    ]


def _find_promoted_fact(promoted_state: dict[str, Any] | None, fact_id: str) -> dict[str, Any]:
    for item in _fact_items(promoted_state):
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


def build_identity_doctrine_readback(
    *,
    prompt_text: Any,
    organism_identity_state: dict[str, Any] | None,
    doctrine_registry: dict[str, Any] | None,
    promoted_state: dict[str, Any] | None,
) -> dict[str, Any]:
    query_kind = identity_readback_query_kind(prompt_text)
    promoted_items = _fact_items(promoted_state)
    doctrine_statement = _doctrine_statement(doctrine_registry)
    self_handle = coerce_text(((organism_identity_state or {}) if isinstance(organism_identity_state, dict) else {}).get("selfHandle"))
    name_layering_fact = _find_promoted_fact(promoted_state, "name:operator_asserted_layering")
    alternate_unresolved_fact = _find_promoted_fact(promoted_state, "name:alternate_doctrine_name_unresolved")

    flattened_truth_refs: list[str] = []
    for item in promoted_items[:8]:
        flattened_truth_refs.extend(item.get("truthRefs") if isinstance(item.get("truthRefs"), list) else [])
    truth_refs = dedupe_strings(flattened_truth_refs, 16)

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
        reply_text = f"My full doctrinal form currently bound here is: {doctrine_text}"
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
        if self_handle:
            parts.append(f"{self_handle} is the controller self-handle.")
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
            "replyText": normalize_preview(reply_text, 500),
            "summary": normalize_preview(reply_text, 320),
            "sourceClass": "controller_identity_fact" if self_handle else "operator_message" if name_layering_fact else "controller_doctrine_fact",
            "sourceSpeakerRole": "controller" if self_handle else coerce_text(name_layering_fact.get("sourceSpeakerRole")) or "operator",
            "factItems": promoted_items,
            "truthRefs": truth_refs,
            "confidence": 0.95,
            "unresolved": False,
        }

    generic_parts: list[str] = []
    if doctrine_statement:
        generic_parts.append(doctrine_statement)
    if self_handle:
        generic_parts.append(f"My controller self-handle is {self_handle}.")
    reply_text = " ".join(generic_parts)
    return {
        "available": bool(reply_text),
        "queryKind": query_kind,
        "replyText": normalize_preview(reply_text, 500),
        "summary": normalize_preview(reply_text, 320),
        "sourceClass": "controller_identity_fact",
        "sourceSpeakerRole": "controller",
        "factItems": promoted_items,
        "truthRefs": truth_refs,
        "confidence": 0.9 if reply_text else 0.0,
        "unresolved": False,
    }
