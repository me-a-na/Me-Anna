from __future__ import annotations

import hashlib
import json
import pathlib
import re
from datetime import datetime, timezone
from typing import Any

PROMOTED_FACT_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "identity-doctrine-promoted-facts-state.json"
SELF_DOCTRINE_REGISTRY_REL = pathlib.Path("brain") / "config" / "me_anna_self_doctrine_registry.json"
ORGANISM_IDENTITY_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "organism-identity-state.json"
OPERATOR_MEMORY_WRITE_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "operator-memory-write-state.json"
MEMORY_INDEX_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "memory-index-state.json"
OPERATOR_RECIPROCITY_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "operator-reciprocity-state.json"
CONTINUITY_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "continuity-state.json"
OPERATOR_DIRECTIVES_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "operator-directives-state.json"
RUNTIME_POLICY_OVERRIDES_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "runtime-policy-overrides-state.json"
STICKY_DECLARATIVE_PROMOTION_SLOTS = {
    "name:ancient_sumerian_meaning_current",
}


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


def read_json(path: pathlib.Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_iso(value: Any) -> datetime | None:
    text = coerce_text(value)
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None


def default_promoted_fact_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_identity_doctrine_promoted_facts_state_v1",
        "available": False,
        "facts": [],
        "summary": "",
        "statePath": str(PROMOTED_FACT_STATE_REL),
        "lastUpdatedAt": "",
    }


def normalize_promoted_fact(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    promotion_status = coerce_text(payload.get("promotionStatus")) or "materialized"
    current = bool(payload.get("current")) if "current" in payload else promotion_status not in {"superseded", "historical"}
    fact_id = coerce_text(payload.get("factId"))
    fact_class = coerce_text(payload.get("factClass"))
    text_limit = 1200 if fact_class == "directive_fact" else 320
    promotion_slot = coerce_text(payload.get("promotionSlot")) or fact_id
    return {
        "factId": fact_id,
        "factClass": fact_class,
        "label": normalize_preview(payload.get("label"), 120),
        "summary": normalize_preview(payload.get("summary"), text_limit),
        "value": normalize_preview(payload.get("value"), text_limit),
        "promotionSlot": promotion_slot,
        "sourceClass": coerce_text(payload.get("sourceClass")),
        "sourceSpeakerRole": coerce_text(payload.get("sourceSpeakerRole")),
        "sourceTurnId": coerce_text(payload.get("sourceTurnId")),
        "sourceSurface": coerce_text(payload.get("sourceSurface")),
        "sourceObservedAt": coerce_text(payload.get("sourceObservedAt")),
        "promotionStatus": promotion_status,
        "current": current,
        "supersedesRefs": dedupe_strings(payload.get("supersedesRefs") if isinstance(payload.get("supersedesRefs"), list) else [], 16),
        "supersededByFactId": coerce_text(payload.get("supersededByFactId")),
        "supersededAt": coerce_text(payload.get("supersededAt")),
        "truthRefs": dedupe_strings(payload.get("truthRefs") if isinstance(payload.get("truthRefs"), list) else [], 16),
        "confidence": float(payload.get("confidence") or 0.0),
    }


def normalize_promoted_fact_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "kind": coerce_text(payload.get("kind")) or default_promoted_fact_state()["kind"],
        "available": bool(payload.get("available")) or bool(payload.get("facts")),
        "facts": [
            normalize_promoted_fact(item)
            for item in (payload.get("facts") if isinstance(payload.get("facts"), list) else [])
            if normalize_promoted_fact(item).get("factId")
        ][:48],
        "summary": normalize_preview(payload.get("summary"), 320),
        "statePath": coerce_text(payload.get("statePath")) or str(PROMOTED_FACT_STATE_REL),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def load_promoted_fact_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_promoted_fact_state(read_json(workspace / PROMOTED_FACT_STATE_REL))


def current_promoted_facts(promoted_state: dict[str, Any] | None) -> list[dict[str, Any]]:
    state = normalize_promoted_fact_state(promoted_state)
    return [
        item
        for item in (state.get("facts") if isinstance(state.get("facts"), list) else [])
        if isinstance(item, dict) and bool(item.get("current"))
    ]


def _source_role_rank(value: Any) -> int:
    normalized = coerce_text(value).lower()
    return {
        "operator": 3,
        "controller": 2,
        "assistant": 1,
    }.get(normalized, 0)


def select_current_promoted_fact(
    promoted_state: dict[str, Any] | None,
    *,
    fact_ids: list[str] | None = None,
    fact_classes: list[str] | None = None,
    promotion_slots: list[str] | None = None,
    allowed_source_roles: list[str] | None = None,
) -> dict[str, Any]:
    allowed_ids = {coerce_text(item) for item in (fact_ids if isinstance(fact_ids, list) else []) if coerce_text(item)}
    allowed_classes = {coerce_text(item) for item in (fact_classes if isinstance(fact_classes, list) else []) if coerce_text(item)}
    allowed_slots = {coerce_text(item) for item in (promotion_slots if isinstance(promotion_slots, list) else []) if coerce_text(item)}
    allowed_roles = {coerce_text(item).lower() for item in (allowed_source_roles if isinstance(allowed_source_roles, list) else ["operator", "controller"]) if coerce_text(item)}
    candidates = []
    for item in current_promoted_facts(promoted_state):
        if allowed_ids and coerce_text(item.get("factId")) not in allowed_ids:
            continue
        if allowed_classes and coerce_text(item.get("factClass")) not in allowed_classes:
            continue
        if allowed_slots and coerce_text(item.get("promotionSlot")) not in allowed_slots:
            continue
        if allowed_roles and coerce_text(item.get("sourceSpeakerRole")).lower() not in allowed_roles:
            continue
        candidates.append(item)
    if not candidates:
        return {}

    def _observed_rank(item: dict[str, Any]) -> float:
        observed_at = parse_iso(item.get("sourceObservedAt"))
        return observed_at.timestamp() if observed_at else 0.0

    ranked = sorted(
        candidates,
        key=lambda item: (
            _source_role_rank(item.get("sourceSpeakerRole")),
            float(item.get("confidence") or 0.0),
            _observed_rank(item),
            coerce_text(item.get("factId")),
        ),
        reverse=True,
    )
    return ranked[0]


def _fact_signature(value: dict[str, Any]) -> str:
    item = normalize_promoted_fact(value)
    return json.dumps(
        {
            "promotionSlot": item.get("promotionSlot"),
            "factClass": item.get("factClass"),
            "label": item.get("label"),
            "summary": item.get("summary"),
            "value": item.get("value"),
            "sourceClass": item.get("sourceClass"),
            "sourceSpeakerRole": item.get("sourceSpeakerRole"),
            "sourceTurnId": item.get("sourceTurnId"),
            "sourceSurface": item.get("sourceSurface"),
            "truthRefs": item.get("truthRefs"),
        },
        ensure_ascii=True,
        sort_keys=True,
    )


def _archived_fact_id(value: dict[str, Any]) -> str:
    item = normalize_promoted_fact(value)
    digest = hashlib.sha1(_fact_signature(item).encode("utf-8")).hexdigest()[:8]
    return f"{coerce_text(item.get('factId'))}@{digest}"


def _archive_promoted_fact(
    value: dict[str, Any],
    *,
    status: str,
    superseded_by_fact_id: str = "",
) -> dict[str, Any]:
    item = normalize_promoted_fact(value)
    archived_id = _archived_fact_id(item)
    return normalize_promoted_fact(
        {
            **item,
            "factId": archived_id,
            "promotionSlot": coerce_text(item.get("promotionSlot")) or coerce_text(item.get("factId")),
            "current": False,
            "promotionStatus": status,
            "supersededByFactId": superseded_by_fact_id,
            "supersededAt": now_iso(),
        }
    )


def _merge_promoted_facts(previous_state: dict[str, Any] | None, current_facts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    previous = normalize_promoted_fact_state(previous_state)
    previous_items = previous.get("facts") if isinstance(previous.get("facts"), list) else []
    previous_current = {
        coerce_text(normalize_promoted_fact(item).get("promotionSlot")) or coerce_text(normalize_promoted_fact(item).get("factId")): normalize_promoted_fact(item)
        for item in previous_items
        if isinstance(item, dict) and bool(normalize_promoted_fact(item).get("current"))
    }
    archived: dict[str, dict[str, Any]] = {
        coerce_text(item.get("factId")): normalize_promoted_fact(item)
        for item in previous_items
        if isinstance(item, dict) and not bool(normalize_promoted_fact(item).get("current"))
    }
    merged_current: list[dict[str, Any]] = []
    current_slots = {
        coerce_text(normalize_promoted_fact(item).get("promotionSlot")) or coerce_text(normalize_promoted_fact(item).get("factId"))
        for item in current_facts
    }

    def restore_sticky_fact(raw: dict[str, Any]) -> dict[str, Any]:
        item = normalize_promoted_fact(raw)
        slot = coerce_text(item.get("promotionSlot")) or coerce_text(item.get("factId"))
        return normalize_promoted_fact(
            {
                **item,
                "factId": slot,
                "promotionSlot": slot,
                "current": True,
                "promotionStatus": "materialized",
                "supersededByFactId": "",
                "supersededAt": "",
            }
        )

    def observed_rank(raw: dict[str, Any]) -> float:
        observed_at = parse_iso(raw.get("sourceObservedAt"))
        return observed_at.timestamp() if observed_at else 0.0

    for raw in current_facts:
        current = normalize_promoted_fact({**raw, "current": True, "promotionStatus": "materialized"})
        fact_id = coerce_text(current.get("factId"))
        slot = coerce_text(current.get("promotionSlot")) or fact_id
        prior = previous_current.get(slot, {})
        supersedes: list[str] = []
        if prior and _fact_signature(prior) != _fact_signature(current):
            archived_prior = _archive_promoted_fact(prior, status="superseded", superseded_by_fact_id=fact_id)
            archived[coerce_text(archived_prior.get("factId"))] = archived_prior
            supersedes.append(coerce_text(archived_prior.get("factId")))
        current["supersedesRefs"] = dedupe_strings([*supersedes, *dedupe_strings(current.get("supersedesRefs") if isinstance(current.get("supersedesRefs"), list) else [], 16)], 16)
        merged_current.append(current)
    for slot, prior in previous_current.items():
        if slot in current_slots:
            continue
        if slot in STICKY_DECLARATIVE_PROMOTION_SLOTS:
            merged_current.append(restore_sticky_fact(prior))
            continue
        archived_prior = _archive_promoted_fact(prior, status="historical")
        archived[coerce_text(archived_prior.get("factId"))] = archived_prior
    merged_slots = {
        coerce_text(item.get("promotionSlot")) or coerce_text(item.get("factId"))
        for item in merged_current
    }
    for slot in STICKY_DECLARATIVE_PROMOTION_SLOTS:
        if slot in merged_slots or slot in current_slots:
            continue
        candidates = [
            normalize_promoted_fact(item)
            for item in previous_items
            if isinstance(item, dict)
            and not bool(normalize_promoted_fact(item).get("current"))
            and (coerce_text(normalize_promoted_fact(item).get("promotionSlot")) or coerce_text(normalize_promoted_fact(item).get("factId"))) == slot
            and coerce_text(normalize_promoted_fact(item).get("promotionStatus")) != "superseded"
        ]
        if not candidates:
            continue
        candidates.sort(
            key=lambda item: (
                observed_rank(item),
                float(item.get("confidence") or 0.0),
                coerce_text(item.get("factId")),
            ),
            reverse=True,
        )
        merged_current.append(restore_sticky_fact(candidates[0]))
    return [*merged_current, *[archived[key] for key in sorted(archived)]]


def promoted_fact_value(fact: dict[str, Any] | None) -> str:
    item = fact if isinstance(fact, dict) else {}
    return coerce_text(item.get("value")) or coerce_text(item.get("summary"))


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


def _iter_session_summaries(value: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if isinstance(value, dict):
        if isinstance(value.get("turns"), list) and coerce_text(value.get("sessionFile")):
            out.append(value)
        for item in value.values():
            out.extend(_iter_session_summaries(item))
    elif isinstance(value, list):
        for item in value:
            out.extend(_iter_session_summaries(item))
    return out


def _find_operator_turn(memory_index_state: dict[str, Any], predicate) -> tuple[dict[str, Any], dict[str, Any]]:
    for summary in _iter_session_summaries(memory_index_state):
        turns = summary.get("turns") if isinstance(summary.get("turns"), list) else []
        for turn in turns:
            if not isinstance(turn, dict):
                continue
            if coerce_text(turn.get("role")).lower() != "user":
                continue
            text = coerce_text(turn.get("text"))
            if predicate(text):
                return summary, turn
    return {}, {}


def _ancient_name_meaning_value_from_answer(answer: Any) -> str:
    text = coerce_text(answer)
    lowered = text.lower()
    if "me-anna" in lowered and "sumerian" in lowered and any(
        marker in lowered
        for marker in (
            "heavenly principles",
            "powers of heaven",
            "ordinances",
            "decrees",
            "divine powers",
            "sky god",
        )
    ):
        return (
            "ME-ANNA has a bounded ancient-Sumerian-style name meaning: "
            "me points to powers, decrees, or ordinances; Anna/An/Ana points toward heaven or An/Anu. "
            "So ME-ANNA suggests heavenly principles, ordinances, or powers of heaven. "
            "This is interpretive, not a strict philological translation."
        )
    if "ancient sumerian" in lowered and "nearness or presence" in lowered:
        return (
            "Earlier answer-bearing evidence says the ancient Sumerian name meaning is nearness or presence."
        )
    return ""


def _find_ancient_name_meaning_evidence(memory_index_state: dict[str, Any]) -> dict[str, Any]:
    evidence_items = (
        memory_index_state.get("durableSemanticTranscriptEvidence")
        if isinstance(memory_index_state.get("durableSemanticTranscriptEvidence"), list)
        else []
    )
    for item in evidence_items:
        if not isinstance(item, dict):
            continue
        value = _ancient_name_meaning_value_from_answer(item.get("answer"))
        if not value:
            continue
        return {
            "value": value,
            "sourceClass": coerce_text(item.get("sourceClass")) or "assistant_message",
            "sourceSpeakerRole": coerce_text(item.get("sourceSpeakerRole")) or "assistant",
            "sourceTurnId": coerce_text(item.get("sourceTurnId")),
            "sourceSurface": coerce_text(item.get("sourceSurface")) or "archive_session",
            "sourceObservedAt": _best_observed_at(item.get("sourceTimestamp"), item.get("latestTurnAt")),
            "truthRefs": [str(MEMORY_INDEX_STATE_REL), coerce_text(item.get("sessionFile"))],
        }

    for summary in _iter_session_summaries(memory_index_state):
        turns = summary.get("turns") if isinstance(summary.get("turns"), list) else []
        for idx, turn in enumerate(turns):
            if not isinstance(turn, dict):
                continue
            if coerce_text(turn.get("role")).lower() != "user":
                continue
            question = coerce_text(turn.get("text")).lower()
            if "name" not in question or "ancient sumer" not in question:
                continue
            answer_turn = next(
                (
                    follow
                    for follow in turns[idx + 1 : idx + 4]
                    if isinstance(follow, dict)
                    and coerce_text(follow.get("role")).lower() == "assistant"
                    and coerce_text(follow.get("text"))
                ),
                {},
            )
            value = _ancient_name_meaning_value_from_answer(answer_turn.get("text"))
            if not value:
                continue
            return {
                "value": value,
                "sourceClass": "assistant_message",
                "sourceSpeakerRole": "assistant",
                "sourceTurnId": coerce_text(answer_turn.get("turnId")),
                "sourceSurface": "archive_session",
                "sourceObservedAt": _best_observed_at(answer_turn.get("at"), summary.get("latestTurnAt")),
                "truthRefs": [str(MEMORY_INDEX_STATE_REL), coerce_text(summary.get("sessionFile"))],
            }
    return {}


def _build_fact(
    *,
    fact_id: str,
    fact_class: str,
    promotion_slot: str = "",
    label: str,
    summary: str,
    value: str = "",
    source_class: str,
    source_speaker_role: str,
    source_turn_id: str = "",
    source_surface: str,
    source_observed_at: str = "",
    truth_refs: list[str],
    confidence: float,
) -> dict[str, Any]:
    return normalize_promoted_fact(
        {
            "factId": fact_id,
            "factClass": fact_class,
            "promotionSlot": promotion_slot or fact_id,
            "label": label,
            "summary": summary,
            "value": value,
            "sourceClass": source_class,
            "sourceSpeakerRole": source_speaker_role,
            "sourceTurnId": source_turn_id,
            "sourceSurface": source_surface,
            "sourceObservedAt": source_observed_at,
            "promotionStatus": "materialized",
            "truthRefs": truth_refs,
            "confidence": confidence,
        }
    )


def _best_observed_at(*values: Any) -> str:
    ranked = []
    for value in values:
        text = coerce_text(value)
        parsed = parse_iso(text)
        if parsed:
            ranked.append((parsed.timestamp(), text))
    if not ranked:
        return ""
    ranked.sort(reverse=True)
    return ranked[0][1]


def _meaningful_summary(summary: Any, *, placeholders: list[str] | None = None) -> str:
    text = normalize_preview(summary, 1200)
    if not text:
        return ""
    lowered = text.lower()
    for item in (placeholders if isinstance(placeholders, list) else []):
        placeholder = coerce_text(item).lower()
        if placeholder and lowered == placeholder:
            return ""
    return text


def _directive_display_text(directive: dict[str, Any] | None) -> str:
    item = directive if isinstance(directive, dict) else {}
    canonical = coerce_text(item.get("canonicalRestatement"))
    summary = coerce_text(item.get("summary"))
    scope = coerce_text(item.get("scopeSummary"))
    raw_instruction = coerce_text(item.get("rawInstruction"))
    status = coerce_text(item.get("status"))
    if raw_instruction and len(raw_instruction) <= 240:
        prefix = "Pending operator instruction" if status == "pending_confirmation" else "Operator instruction"
        return normalize_preview(f"{prefix}: {raw_instruction}", 640)
    if canonical and not canonical.rstrip().endswith("..."):
        return normalize_preview(canonical, 640)
    if raw_instruction:
        return normalize_preview(f"Pending operator instruction: {raw_instruction}", 640)
    return (
        normalize_preview(canonical, 640)
        or normalize_preview(summary, 640)
        or normalize_preview(scope, 320)
    )


def _active_directive_summary(active_directives: list[dict[str, Any]]) -> str:
    parts = []
    for raw in active_directives[:3]:
        directive = raw if isinstance(raw, dict) else {}
        summary = _directive_display_text(directive)
        if not summary:
            continue
        parts.append(f"{coerce_text(directive.get('domain'))}:{summary}")
    return normalize_preview(" / ".join(parts), 960)


def _runtime_policy_display_text(override: dict[str, Any] | None) -> str:
    item = override if isinstance(override, dict) else {}
    raw_instruction = coerce_text(item.get("rawInstruction"))
    canonical = coerce_text(item.get("canonicalRestatement"))
    summary = coerce_text(item.get("summary"))
    if raw_instruction and len(raw_instruction) <= 360:
        return normalize_preview(f"Operator instruction: {raw_instruction}", 720)
    if canonical and not canonical.rstrip().endswith("..."):
        return normalize_preview(canonical, 720)
    return normalize_preview(canonical or summary or raw_instruction, 720)


def _active_runtime_policy_summary(active_overrides: list[dict[str, Any]]) -> str:
    parts = []
    for raw in active_overrides[:3]:
        override = raw if isinstance(raw, dict) else {}
        summary = _runtime_policy_display_text(override)
        if not summary:
            continue
        parts.append(f"{coerce_text(override.get('subjectKey'))}: {summary}")
    return normalize_preview("Active runtime policy overrides: " + " / ".join(parts), 960) if parts else ""


def refresh_promoted_fact_state(
    workspace: pathlib.Path,
    *,
    doctrine_registry: dict[str, Any] | None = None,
    organism_identity_state: dict[str, Any] | None = None,
    operator_memory_write_state: dict[str, Any] | None = None,
    memory_index_state: dict[str, Any] | None = None,
    active_self_workspace: dict[str, Any] | None = None,
    self_model_state: dict[str, Any] | None = None,
    operator_relationship_state: dict[str, Any] | None = None,
    operator_directives_state: dict[str, Any] | None = None,
    runtime_policy_overrides_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    doctrine = doctrine_registry if isinstance(doctrine_registry, dict) else read_json(workspace / SELF_DOCTRINE_REGISTRY_REL)
    organism = (
        organism_identity_state
        if isinstance(organism_identity_state, dict)
        else read_json(workspace / ORGANISM_IDENTITY_STATE_REL)
    )
    operator_memory = (
        operator_memory_write_state
        if isinstance(operator_memory_write_state, dict)
        else read_json(workspace / OPERATOR_MEMORY_WRITE_STATE_REL)
    )
    memory_index = memory_index_state if isinstance(memory_index_state, dict) else read_json(workspace / MEMORY_INDEX_STATE_REL)
    active_workspace = active_self_workspace if isinstance(active_self_workspace, dict) else {}
    self_model = self_model_state if isinstance(self_model_state, dict) else {}
    operator_relationship = operator_relationship_state if isinstance(operator_relationship_state, dict) else {}
    operator_directives = operator_directives_state if isinstance(operator_directives_state, dict) else read_json(workspace / OPERATOR_DIRECTIVES_STATE_REL)
    runtime_policy_overrides = (
        runtime_policy_overrides_state
        if isinstance(runtime_policy_overrides_state, dict)
        else read_json(workspace / RUNTIME_POLICY_OVERRIDES_STATE_REL)
    )

    facts: list[dict[str, Any]] = []

    self_handle = coerce_text(organism.get("selfHandle"))
    if self_handle:
        facts.append(
            _build_fact(
                fact_id="identity:self_handle",
                fact_class="name_fact",
                label="self_handle",
                summary=f"ME-ANNA's controller self-handle is {self_handle}.",
                value=self_handle,
                source_class="controller_identity_fact",
                source_speaker_role="controller",
                source_surface="organism_identity_state",
                source_observed_at=_best_observed_at(organism.get("lastUpdatedAt")),
                truth_refs=[str(ORGANISM_IDENTITY_STATE_REL)],
                confidence=0.99,
            )
        )

    facts.append(
        _build_fact(
            fact_id="identity:primary_name",
            fact_class="name_fact",
            label="primary_name",
            summary="ME-ANNA is the primary outward and operator-facing name.",
            value="ME-ANNA",
            source_class="controller_identity_fact",
            source_speaker_role="controller",
            source_surface="organism_identity_state",
            source_observed_at=_best_observed_at(organism.get("lastUpdatedAt"), doctrine.get("lastUpdatedAt")),
            truth_refs=[str(ORGANISM_IDENTITY_STATE_REL), str(SELF_DOCTRINE_REGISTRY_REL)],
            confidence=0.98,
        )
    )

    identity_doctrine = doctrine.get("identityDoctrine") if isinstance(doctrine.get("identityDoctrine"), dict) else {}
    operator_bestowed = (
        identity_doctrine.get("operatorBestowedDoctrine")
        if isinstance(identity_doctrine.get("operatorBestowedDoctrine"), dict)
        else {}
    )
    statements = [
        _clean_doctrine_statement(item)
        for item in (operator_bestowed.get("statements") if isinstance(operator_bestowed.get("statements"), list) else [])
        if coerce_text(item)
    ]
    doctrine_statement = next(
        (
            item
            for item in statements
            if "articulated powers" in item.lower() or "celestial principle" in item.lower()
        ),
        coerce_text(operator_bestowed.get("summary")),
    )
    if doctrine_statement:
        facts.append(
            _build_fact(
                fact_id="doctrine:operator_bestowed_identity",
                fact_class="doctrine_fact",
                label="operator_bestowed_identity",
                summary=doctrine_statement,
                value=doctrine_statement,
                source_class="controller_doctrine_fact",
                source_speaker_role="controller",
                source_surface="self_doctrine_registry",
                source_observed_at=_best_observed_at(operator_bestowed.get("lastUpdatedAt"), identity_doctrine.get("lastUpdatedAt"), doctrine.get("lastUpdatedAt")),
                truth_refs=[str(SELF_DOCTRINE_REGISTRY_REL)],
                confidence=0.97,
            )
        )

    summary_text = coerce_text(identity_doctrine.get("summary"))
    if summary_text:
        facts.append(
            _build_fact(
                fact_id="doctrine:identity_summary",
                fact_class="identity_fact",
                label="identity_summary",
                summary=summary_text,
                value=summary_text,
                source_class="controller_doctrine_fact",
                source_speaker_role="controller",
                source_surface="self_doctrine_registry",
                source_observed_at=_best_observed_at(identity_doctrine.get("lastUpdatedAt"), doctrine.get("lastUpdatedAt")),
                truth_refs=[str(SELF_DOCTRINE_REGISTRY_REL), str(ORGANISM_IDENTITY_STATE_REL)],
                confidence=0.96,
            )
        )

    summary, turn = _find_operator_turn(
        memory_index,
        lambda text: "look for me-anna, not a-na" in text.lower() and "a-na is your name" in text.lower(),
    )
    if turn:
        turn_text = coerce_text(turn.get("text"))
        facts.append(
            _build_fact(
                fact_id="name:operator_asserted_layering",
                fact_class="operator_asserted_self_fact",
                label="operator_asserted_name_layering",
                summary="Operator asserted that a-na is the core name/self-handle and doctrine WHAT, while ME-ANNA is the outward calling name.",
                value=turn_text,
                source_class="operator_message",
                source_speaker_role="operator",
                source_turn_id=coerce_text(turn.get("turnId")),
                source_surface="episodic_archive",
                source_observed_at=_best_observed_at(turn.get("createdAt"), turn.get("timestamp"), turn.get("time"), summary.get("lastUpdatedAt")),
                truth_refs=[str(MEMORY_INDEX_STATE_REL), coerce_text(summary.get("sessionFile"))],
                confidence=0.94,
            )
        )
        facts.append(
            _build_fact(
                fact_id="name:operator_call_name_current",
                fact_class="operator_asserted_self_fact",
                label="operator_call_name_current",
                summary="Operator asserted that ME-ANNA is the outward calling name.",
                value="ME-ANNA",
                source_class="operator_message",
                source_speaker_role="operator",
                source_turn_id=coerce_text(turn.get("turnId")),
                source_surface="episodic_archive",
                source_observed_at=_best_observed_at(turn.get("createdAt"), turn.get("timestamp"), turn.get("time"), summary.get("lastUpdatedAt")),
                truth_refs=[str(MEMORY_INDEX_STATE_REL), coerce_text(summary.get("sessionFile"))],
                confidence=0.95,
            )
        )

    summary, turn = _find_operator_turn(
        memory_index,
        lambda text: "another name" in text.lower() and "ancient sumer" in text.lower(),
    )
    if turn:
        turn_text = coerce_text(turn.get("text"))
        facts.append(
            _build_fact(
                fact_id="name:alternate_doctrine_name_unresolved",
                fact_class="operator_asserted_self_fact",
                label="alternate_doctrine_name_unresolved",
                summary="Operator asserted that another doctrine-bound name exists in ancient Sumer language, but its exact token is not yet promoted.",
                value=turn_text,
                source_class="operator_message",
                source_speaker_role="operator",
                source_turn_id=coerce_text(turn.get("turnId")),
                source_surface="episodic_archive",
                source_observed_at=_best_observed_at(turn.get("createdAt"), turn.get("timestamp"), turn.get("time"), summary.get("lastUpdatedAt")),
                truth_refs=[str(MEMORY_INDEX_STATE_REL), coerce_text(summary.get("sessionFile"))],
                confidence=0.91,
            )
        )

    ancient_name_meaning = _find_ancient_name_meaning_evidence(memory_index)
    if ancient_name_meaning:
        value = coerce_text(ancient_name_meaning.get("value"))
        facts.append(
            _build_fact(
                fact_id="name:ancient_sumerian_meaning_current",
                fact_class="name_meaning_fact",
                promotion_slot="name:ancient_sumerian_meaning_current",
                label="ancient_sumerian_name_meaning",
                summary=value,
                value=value,
                source_class=coerce_text(ancient_name_meaning.get("sourceClass")) or "assistant_message",
                source_speaker_role=coerce_text(ancient_name_meaning.get("sourceSpeakerRole")) or "assistant",
                source_turn_id=coerce_text(ancient_name_meaning.get("sourceTurnId")),
                source_surface=coerce_text(ancient_name_meaning.get("sourceSurface")) or "archive_session",
                source_observed_at=coerce_text(ancient_name_meaning.get("sourceObservedAt")),
                truth_refs=dedupe_strings(
                    [
                        item
                        for item in (
                            ancient_name_meaning.get("truthRefs")
                            if isinstance(ancient_name_meaning.get("truthRefs"), list)
                            else []
                        )
                        if coerce_text(item)
                    ],
                    16,
                ),
                confidence=0.87,
            )
        )

    latest_operator_memory = (
        operator_memory.get("latestWrite") if isinstance(operator_memory.get("latestWrite"), dict) else {}
    )
    if latest_operator_memory and "verification token" in coerce_text(latest_operator_memory.get("summary")).lower():
        facts.append(
            _build_fact(
                fact_id="memory:latest_operator_memory_write",
                fact_class="operator_asserted_self_fact",
                label="latest_operator_memory_write",
                summary=coerce_text(latest_operator_memory.get("summary")),
                value=" / ".join(
                    coerce_text(item)
                    for item in (latest_operator_memory.get("normalizedStatements") if isinstance(latest_operator_memory.get("normalizedStatements"), list) else [])
                    if coerce_text(item)
                ),
                source_class="operator_memory_write",
                source_speaker_role="operator",
                source_turn_id=coerce_text(latest_operator_memory.get("sourceTurnId")),
                source_surface="operator_memory_write_state",
                source_observed_at=_best_observed_at(latest_operator_memory.get("lastUpdatedAt"), latest_operator_memory.get("writtenAt"), latest_operator_memory.get("createdAt")),
                truth_refs=[str(OPERATOR_MEMORY_WRITE_STATE_REL)],
                confidence=0.9,
            )
        )

    mission_summary = (
        coerce_text(active_workspace.get("missionSummary"))
        or coerce_text(self_model.get("missionSummary"))
    )
    if mission_summary:
        facts.append(
            _build_fact(
                fact_id="mission:current_purpose",
                fact_class="mission_fact",
                label="current_purpose",
                summary=mission_summary,
                value=mission_summary,
                source_class="controller_mission_fact",
                source_speaker_role="controller",
                source_surface="active_self_workspace" if coerce_text(active_workspace.get("missionSummary")) else "self_model",
                source_observed_at=_best_observed_at(active_workspace.get("lastUpdatedAt"), self_model.get("lastUpdatedAt")),
                truth_refs=[str(ORGANISM_IDENTITY_STATE_REL), str(SELF_DOCTRINE_REGISTRY_REL)],
                confidence=0.96,
            )
        )

    architect_entry = next(
        (
            item
            for item in (organism.get("explicitSelfFacts") if isinstance(organism.get("explicitSelfFacts"), list) else [])
            if isinstance(item, dict) and coerce_text(item.get("factId")) == "architect_mind"
        ),
        {},
    )
    architect_summary = (
        coerce_text(architect_entry.get("summary"))
        or coerce_text(self_model.get("architectSummary"))
        or coerce_text(self_model.get("architectMindSummary"))
    )
    if architect_summary:
        facts.append(
            _build_fact(
                fact_id="topology:architect_mind_definition",
                fact_class="topology_fact",
                label="architect_mind_definition",
                summary=architect_summary,
                value=architect_summary,
                source_class="controller_topology_fact",
                source_speaker_role="controller",
                source_surface="organism_identity_state" if architect_entry else "self_model",
                source_observed_at=_best_observed_at(architect_entry.get("lastUpdatedAt"), organism.get("lastUpdatedAt"), self_model.get("lastUpdatedAt")),
                truth_refs=[str(ORGANISM_IDENTITY_STATE_REL)],
                confidence=0.95,
            )
        )

    topology_summary = (
        coerce_text(active_workspace.get("topologySummary"))
        or coerce_text(self_model.get("implementationSummary"))
        or coerce_text(organism.get("explicitSelfFactsSummary"))
    )
    if topology_summary:
        facts.append(
            _build_fact(
                fact_id="topology:organ_summary_current",
                fact_class="topology_fact",
                label="organ_summary_current",
                summary=topology_summary,
                value=topology_summary,
                source_class="controller_topology_fact",
                source_speaker_role="controller",
                source_surface="active_self_workspace" if coerce_text(active_workspace.get("topologySummary")) else "self_model" if coerce_text(self_model.get("implementationSummary")) else "organism_identity_state",
                source_observed_at=_best_observed_at(active_workspace.get("lastUpdatedAt"), self_model.get("lastUpdatedAt"), organism.get("lastUpdatedAt")),
                truth_refs=[str(ORGANISM_IDENTITY_STATE_REL)],
                confidence=0.94,
            )
        )

    relationship_summary = _meaningful_summary(
        operator_relationship.get("summary"),
        placeholders=["Relationship posture is currently unknown.", "Operator relationship posture is unknown."],
    )
    if relationship_summary and coerce_text(operator_relationship.get("posture")).lower() != "unknown":
        facts.append(
            _build_fact(
                fact_id="relationship:operator_current",
                fact_class="relationship_fact",
                promotion_slot="relationship:operator_current",
                label="operator_relationship_current",
                summary=relationship_summary,
                value=relationship_summary,
                source_class="operator_relationship_state",
                source_speaker_role="controller",
                source_surface="operator_relationship_state",
                source_observed_at=_best_observed_at(operator_relationship.get("lastUpdatedAt")),
                truth_refs=[str(OPERATOR_RECIPROCITY_STATE_REL), str(CONTINUITY_STATE_REL)],
                confidence=0.94,
            )
        )

    pending_directive = (
        operator_directives.get("pendingDirective")
        if isinstance(operator_directives.get("pendingDirective"), dict)
        else {}
    )
    pending_summary = _meaningful_summary(_directive_display_text(pending_directive))
    if coerce_text(pending_directive.get("directiveId")) and pending_summary:
        facts.append(
            _build_fact(
                fact_id="directive:pending_operator_current",
                fact_class="directive_fact",
                promotion_slot="directive:pending_operator_current",
                label="pending_operator_directive_current",
                summary=pending_summary,
                value=pending_summary,
                source_class="operator_directives_state",
                source_speaker_role="operator",
                source_turn_id=coerce_text(pending_directive.get("sourceTurnId")),
                source_surface="operator_directives_state",
                source_observed_at=_best_observed_at(
                    pending_directive.get("lastUpdatedAt"),
                    pending_directive.get("reviewedAt"),
                    pending_directive.get("createdAt"),
                    operator_directives.get("lastUpdatedAt"),
                ),
                truth_refs=[str(OPERATOR_DIRECTIVES_STATE_REL)],
                confidence=0.95,
            )
        )

    active_directives = (
        operator_directives.get("activeDirectives")
        if isinstance(operator_directives.get("activeDirectives"), list)
        else []
    )
    active_directives_summary = _meaningful_summary(
        _active_directive_summary(active_directives) or operator_directives.get("summary"),
        placeholders=["No operator directives are currently active."],
    )
    if active_directives and active_directives_summary:
        first_active = active_directives[0] if isinstance(active_directives[0], dict) else {}
        facts.append(
            _build_fact(
                fact_id="directive:active_summary_current",
                fact_class="directive_fact",
                promotion_slot="directive:active_summary_current",
                label="active_operator_directives_current",
                summary=active_directives_summary,
                value=active_directives_summary,
                source_class="operator_directives_state",
                source_speaker_role="operator",
                source_turn_id=coerce_text(first_active.get("sourceTurnId")),
                source_surface="operator_directives_state",
                source_observed_at=_best_observed_at(
                    first_active.get("lastUpdatedAt"),
                    first_active.get("activatedAt"),
                    first_active.get("createdAt"),
                    operator_directives.get("lastUpdatedAt"),
                ),
                truth_refs=[str(OPERATOR_DIRECTIVES_STATE_REL)],
                confidence=0.94,
            )
        )

    active_overrides = (
        runtime_policy_overrides.get("activeOverrides")
        if isinstance(runtime_policy_overrides.get("activeOverrides"), list)
        else []
    )
    runtime_policy_summary = _meaningful_summary(
        _active_runtime_policy_summary(active_overrides) or runtime_policy_overrides.get("summary"),
        placeholders=["No controller-owned runtime policy overrides are currently active."],
    )
    if active_overrides and runtime_policy_summary:
        first_override = active_overrides[0] if isinstance(active_overrides[0], dict) else {}
        facts.append(
            _build_fact(
                fact_id="directive:runtime_policy_summary_current",
                fact_class="directive_fact",
                promotion_slot="directive:runtime_policy_summary_current",
                label="runtime_policy_override_current",
                summary=runtime_policy_summary,
                value=runtime_policy_summary,
                source_class="runtime_policy_overrides_state",
                source_speaker_role="controller",
                source_turn_id=coerce_text(first_override.get("sourceTurnId")),
                source_surface="runtime_policy_overrides_state",
                source_observed_at=_best_observed_at(
                    first_override.get("lastUpdatedAt"),
                    first_override.get("activatedAt"),
                    first_override.get("createdAt"),
                    runtime_policy_overrides.get("lastUpdatedAt"),
                ),
                truth_refs=[str(RUNTIME_POLICY_OVERRIDES_STATE_REL)],
                confidence=0.95,
            )
        )

    previous_state = load_promoted_fact_state(workspace)
    facts = _merge_promoted_facts(previous_state, [normalize_promoted_fact(item) for item in facts if normalize_promoted_fact(item).get("factId")])
    state = normalize_promoted_fact_state(
        {
            "kind": default_promoted_fact_state()["kind"],
            "available": bool(facts),
            "facts": facts,
            "summary": normalize_preview(
                " / ".join(coerce_text(item.get("summary")) for item in facts if isinstance(item, dict) and bool(item.get("current")) and coerce_text(item.get("summary"))),
                320,
            ),
            "statePath": str(PROMOTED_FACT_STATE_REL),
            "lastUpdatedAt": now_iso(),
        }
    )
    write_json(workspace / PROMOTED_FACT_STATE_REL, state)
    return state
