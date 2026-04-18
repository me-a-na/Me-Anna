from __future__ import annotations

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
    return {
        "factId": coerce_text(payload.get("factId")),
        "factClass": coerce_text(payload.get("factClass")),
        "label": normalize_preview(payload.get("label"), 120),
        "summary": normalize_preview(payload.get("summary"), 320),
        "value": normalize_preview(payload.get("value"), 220),
        "sourceClass": coerce_text(payload.get("sourceClass")),
        "sourceSpeakerRole": coerce_text(payload.get("sourceSpeakerRole")),
        "sourceTurnId": coerce_text(payload.get("sourceTurnId")),
        "sourceSurface": coerce_text(payload.get("sourceSurface")),
        "promotionStatus": coerce_text(payload.get("promotionStatus")) or "materialized",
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
        ][:24],
        "summary": normalize_preview(payload.get("summary"), 320),
        "statePath": coerce_text(payload.get("statePath")) or str(PROMOTED_FACT_STATE_REL),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def load_promoted_fact_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_promoted_fact_state(read_json(workspace / PROMOTED_FACT_STATE_REL))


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


def _build_fact(
    *,
    fact_id: str,
    fact_class: str,
    label: str,
    summary: str,
    value: str = "",
    source_class: str,
    source_speaker_role: str,
    source_turn_id: str = "",
    source_surface: str,
    truth_refs: list[str],
    confidence: float,
) -> dict[str, Any]:
    return normalize_promoted_fact(
        {
            "factId": fact_id,
            "factClass": fact_class,
            "label": label,
            "summary": summary,
            "value": value,
            "sourceClass": source_class,
            "sourceSpeakerRole": source_speaker_role,
            "sourceTurnId": source_turn_id,
            "sourceSurface": source_surface,
            "promotionStatus": "materialized",
            "truthRefs": truth_refs,
            "confidence": confidence,
        }
    )


def refresh_promoted_fact_state(
    workspace: pathlib.Path,
    *,
    doctrine_registry: dict[str, Any] | None = None,
    organism_identity_state: dict[str, Any] | None = None,
    operator_memory_write_state: dict[str, Any] | None = None,
    memory_index_state: dict[str, Any] | None = None,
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
                source_surface="episodic_archive",
                truth_refs=[str(MEMORY_INDEX_STATE_REL), coerce_text(summary.get("sessionFile"))],
                confidence=0.94,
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
                source_surface="episodic_archive",
                truth_refs=[str(MEMORY_INDEX_STATE_REL), coerce_text(summary.get("sessionFile"))],
                confidence=0.91,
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
                truth_refs=[str(OPERATOR_MEMORY_WRITE_STATE_REL)],
                confidence=0.9,
            )
        )

    facts = [normalize_promoted_fact(item) for item in facts if normalize_promoted_fact(item).get("factId")]
    state = normalize_promoted_fact_state(
        {
            "kind": default_promoted_fact_state()["kind"],
            "available": bool(facts),
            "facts": facts,
            "summary": normalize_preview(
                " / ".join(coerce_text(item.get("summary")) for item in facts[:4] if coerce_text(item.get("summary"))),
                320,
            ),
            "statePath": str(PROMOTED_FACT_STATE_REL),
            "lastUpdatedAt": now_iso(),
        }
    )
    write_json(workspace / PROMOTED_FACT_STATE_REL, state)
    return state
