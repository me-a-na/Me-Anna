#!/usr/bin/env python3
"""Controller-owned outcome-awareness state for ME-ANNA.

Outcome awareness is metacognitive evidence: it records what the controller
knows happened after a turn/action. It does not own meaning, speech, memory,
doctrine, or action authority.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import hashlib
import json
import uuid


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
OUTCOME_AWARENESS_STATE_REL = Path("brain") / "_state" / "lifecycle" / "outcome-awareness-state.json"
OUTCOME_AWARENESS_EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "outcome-awareness-events.jsonl"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 240) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."


def coerce_string_list(value: Any, max_items: int = 16) -> list[str]:
    out: list[str] = []
    for raw in value if isinstance(value, list) else []:
        text = coerce_text(raw)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


def read_json(path: Path, default: Any) -> Any:
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default
    return default


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")


def payload_size(value: Any) -> dict[str, int]:
    try:
        text = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    except Exception:
        text = coerce_text(value)
    return {"chars": len(text), "approxTokens": max(1, len(text) // 4) if text else 0}


def stable_outcome_id(turn_id: str, outcome_class: str, source_ref: str = "") -> str:
    seed = "|".join([coerce_text(turn_id), coerce_text(outcome_class), coerce_text(source_ref)])
    if not seed.strip("|"):
        return f"outcome_{uuid.uuid4().hex[:16]}"
    return "outcome_" + hashlib.sha256(seed.encode("utf-8", errors="replace")).hexdigest()[:16]


def opened_surface_ids_from_shadow(shadow_bundle: dict[str, Any] | None) -> list[str]:
    shadow = shadow_bundle if isinstance(shadow_bundle, dict) else {}
    selected = shadow.get("selectedEvidenceDeck") if isinstance(shadow.get("selectedEvidenceDeck"), dict) else {}
    out: list[str] = []
    for item in selected.get("openedSurfaceIds") if isinstance(selected.get("openedSurfaceIds"), list) else []:
        text = coerce_text(item)
        if text and text not in out:
            out.append(text)
    return out


def fact_refs_from_shadow(shadow_bundle: dict[str, Any] | None) -> list[str]:
    shadow = shadow_bundle if isinstance(shadow_bundle, dict) else {}
    decision = shadow.get("mainCtlDecision") if isinstance(shadow.get("mainCtlDecision"), dict) else {}
    if not decision:
        decision = shadow.get("semanticDraft") if isinstance(shadow.get("semanticDraft"), dict) else {}
    refs = [
        *coerce_string_list(decision.get("requiredFactsForAnswer"), max_items=24),
        *coerce_string_list(decision.get("supportingFacts"), max_items=24),
    ]
    return coerce_string_list(refs, max_items=32)


def validation_status_from_shadow(shadow_bundle: dict[str, Any] | None) -> str:
    shadow = shadow_bundle if isinstance(shadow_bundle, dict) else {}
    validation = shadow.get("validation") if isinstance(shadow.get("validation"), dict) else {}
    return coerce_text(validation.get("status")) or "unknown"


def external_verification_status_from_contracts(contracts: list[dict[str, Any]] | None) -> str:
    for raw in contracts if isinstance(contracts, list) else []:
        item = raw if isinstance(raw, dict) else {}
        if coerce_text(item.get("outcomeAwarenessClass")) != "external_reference_verification":
            continue
        explicit_status = coerce_text(item.get("externalVerificationStatus") or item.get("external_verification_status"))
        if explicit_status:
            return explicit_status
        statements = item.get("normalizedStatements") if isinstance(item.get("normalizedStatements"), list) else []
        joined = " ".join(coerce_text(statement) for statement in statements)
        lowered = joined.lower()
        if "support some claims" in lowered or "partially externally supported" in lowered:
            return "partially_externally_supported"
        if "did not substantively verify" in lowered or "not substantively verify" in lowered:
            return "not_substantively_verified"
        if "externally supported" in lowered or "current-turn external_reference_surface receipts" in lowered:
            return "externally_supported"
        return "attempted"
    return ""


def write_result_refs(results: list[dict[str, Any]] | None) -> list[dict[str, str]]:
    refs: list[dict[str, str]] = []
    for raw in results if isinstance(results, list) else []:
        item = raw if isinstance(raw, dict) else {}
        writer = coerce_text(item.get("writerKey"))
        status = coerce_text(item.get("status"))
        if not writer and not status:
            continue
        refs.append(
            {
                "writerKey": writer,
                "status": status,
                "writeId": coerce_text(item.get("writeId")),
                "writeClass": coerce_text(item.get("writeClass")),
                "outcomeAwarenessClass": coerce_text(item.get("outcomeAwarenessClass")),
                "targetPath": coerce_text(item.get("targetPath")),
            }
        )
        if len(refs) >= 8:
            break
    return refs


def write_status_passed(status: str) -> bool:
    return coerce_text(status).lower() in {"pass", "passed", "committed", "materialized", "written"}


def infer_outcome_class(
    *,
    opened_surface_ids: list[str],
    operator_write_contracts: list[dict[str, Any]] | None,
    operator_write_results: list[dict[str, Any]] | None,
) -> str:
    for raw in operator_write_contracts if isinstance(operator_write_contracts, list) else []:
        item = raw if isinstance(raw, dict) else {}
        outcome_class = coerce_text(item.get("outcomeAwarenessClass"))
        if outcome_class:
            return outcome_class
    if "external_reference_surface" in opened_surface_ids:
        return "external_reference_attempt"
    if operator_write_results:
        return "write_outcome"
    return "turn_outcome"


def build_outcome_awareness_record(
    *,
    turn_id: str,
    session_key: str,
    source_ref: str,
    prompt_text: str,
    shadow_bundle: dict[str, Any] | None,
    operator_write_contracts: list[dict[str, Any]] | None = None,
    operator_write_results: list[dict[str, Any]] | None = None,
    delivery_receipt: dict[str, Any] | None = None,
) -> dict[str, Any]:
    opened = opened_surface_ids_from_shadow(shadow_bundle)
    outcome_class = infer_outcome_class(
        opened_surface_ids=opened,
        operator_write_contracts=operator_write_contracts,
        operator_write_results=operator_write_results,
    )
    external_status = external_verification_status_from_contracts(operator_write_contracts)
    writes = write_result_refs(operator_write_results)
    validation_status = validation_status_from_shadow(shadow_bundle)
    result_status = "recorded"
    if any(write_status_passed(ref.get("status", "")) for ref in writes):
        result_status = "write_committed"
    elif validation_status == "PASS":
        result_status = "validated"
    if external_status == "not_substantively_verified":
        summary = "External-reference action completed with current-turn receipts but did not substantively verify the requested claim."
    elif external_status == "partially_externally_supported":
        summary = "External-reference action completed with current-turn receipts supporting some claims while other requested doctrine elements remained unverified."
    elif external_status == "externally_supported":
        summary = "External-reference action completed with current-turn receipts supporting at least some requested claims."
    elif outcome_class == "write_outcome":
        summary = "A controller write outcome was recorded from typed write receipts."
    else:
        summary = "Controller turn outcome was recorded from Main/CTL validation and opened-surface evidence."
    evidence_refs = [
        *fact_refs_from_shadow(shadow_bundle),
        *[ref.get("writeId", "") for ref in writes],
    ]
    receipt = delivery_receipt if isinstance(delivery_receipt, dict) else {}
    memory_depth_ladder = {
        "layer0_summary": summary,
        "layer1_structuredRefs": coerce_string_list(evidence_refs, max_items=12),
        "layer2_exactSourceRefs": [
            coerce_text(ref.get("targetPath"))
            for ref in writes
            if isinstance(ref, dict) and coerce_text(ref.get("targetPath"))
        ][:8],
        "layer3_rawRetrievalPolicy": "open exact source surfaces or visible transcript frames only when Main/CTL requires exact text/code/source evidence",
        "selectionOwner": "main_ctl",
        "inspiredBy": "DeepSeek-style compressed global context plus selective sparse/raw deepening; implemented here as controller memory-depth policy, not model internals.",
    }
    return {
        "kind": "me_anna_outcome_awareness_record_v1",
        "outcomeId": stable_outcome_id(turn_id, outcome_class, source_ref),
        "createdAt": now_iso(),
        "turnId": coerce_text(turn_id),
        "sessionKey": coerce_text(session_key),
        "sourceRef": coerce_text(source_ref),
        "promptSummary": normalize_preview(prompt_text, 220),
        "outcomeClass": outcome_class,
        "resultStatus": result_status,
        "awarenessStatus": "controller_recorded",
        "introspectionStatus": "known_to_controller_and_openable_as_evidence",
        "openedSurfaceIds": opened,
        "validationStatus": validation_status,
        "externalVerificationStatus": external_status,
        "writeResults": writes,
        "deliveryReceipt": {
            "status": coerce_text(receipt.get("status")),
            "deliveryMessageId": coerce_text(receipt.get("deliveryMessageId") or receipt.get("messageId")),
            "deliveredAt": coerce_text(receipt.get("deliveredAt")),
        },
        "evidenceRefs": coerce_string_list(evidence_refs, max_items=32),
        "summary": summary,
        "memoryDepthLadder": memory_depth_ladder,
        "authorityBoundary": (
            "Outcome awareness is controller-owned evidence about what happened; "
            "it does not own speech, semantic meaning, memory, doctrine, or action authority."
        ),
        "futureHooks": {
            "proposalCompilerSeed": True,
            "evaluationPlanSeed": True,
            "cfcFeatureSeed": True,
            "imaginariumInputEligible": True,
            "dreamerWorldModelTupleSeed": True,
            "activatedNow": False,
        },
    }


def normalize_outcome_awareness_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    recent = payload.get("recentOutcomes") if isinstance(payload.get("recentOutcomes"), list) else []
    latest = payload.get("latestOutcome") if isinstance(payload.get("latestOutcome"), dict) else (recent[0] if recent and isinstance(recent[0], dict) else {})
    return {
        "kind": "me_anna_outcome_awareness_state_v1",
        "available": bool(latest or recent),
        "latestOutcome": latest,
        "recentOutcomes": [item for item in recent if isinstance(item, dict)][:12],
        "summary": normalize_preview((latest or {}).get("summary"), 300),
        "statePath": str(OUTCOME_AWARENESS_STATE_REL),
        "eventsPath": str(OUTCOME_AWARENESS_EVENTS_REL),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")) or coerce_text((latest or {}).get("createdAt")),
    }


def load_state(workspace: Path | None = None) -> dict[str, Any]:
    root = workspace or WORKSPACE_ROOT
    return normalize_outcome_awareness_state(read_json(root / OUTCOME_AWARENESS_STATE_REL, {}))


def record_outcome(workspace: Path, record: dict[str, Any]) -> dict[str, Any]:
    item = record if isinstance(record, dict) else {}
    if not coerce_text(item.get("outcomeId")):
        item = {**item, "outcomeId": stable_outcome_id(item.get("turnId", ""), item.get("outcomeClass", ""), item.get("sourceRef", ""))}
    if not coerce_text(item.get("createdAt")):
        item = {**item, "createdAt": now_iso()}
    previous = load_state(workspace)
    recent = [item]
    for old in previous.get("recentOutcomes") if isinstance(previous.get("recentOutcomes"), list) else []:
        if isinstance(old, dict) and coerce_text(old.get("outcomeId")) != coerce_text(item.get("outcomeId")):
            recent.append(old)
        if len(recent) >= 12:
            break
    state = normalize_outcome_awareness_state(
        {
            "available": True,
            "latestOutcome": item,
            "recentOutcomes": recent,
            "lastUpdatedAt": coerce_text(item.get("createdAt")) or now_iso(),
        }
    )
    write_json(workspace / OUTCOME_AWARENESS_STATE_REL, state)
    append_jsonl(workspace / OUTCOME_AWARENESS_EVENTS_REL, item)
    return state


def surface_payload(base_deck: dict[str, Any] | None = None, request: dict[str, Any] | None = None) -> dict[str, Any]:
    base = base_deck if isinstance(base_deck, dict) else {}
    workspace_text = coerce_text(base.get("workspaceRoot") or base.get("workspace") or base.get("workspaceDir"))
    workspace = Path(workspace_text).resolve() if workspace_text else WORKSPACE_ROOT
    state = load_state(workspace)
    latest = state.get("latestOutcome") if isinstance(state.get("latestOutcome"), dict) else {}
    facts: list[dict[str, Any]] = []
    if latest:
        source_ref = str(OUTCOME_AWARENESS_STATE_REL)
        facts.extend(
            [
                {
                    "factId": "outcome_awareness:latest_outcome",
                    "factKind": "outcome_awareness_latest",
                    "sourceRole": "controller",
                    "sourceSurface": "outcome_awareness_surface",
                    "sourceRef": source_ref,
                    "text": normalize_preview(latest.get("summary"), 420),
                    "freshnessClass": "fresh",
                    "confidence": 0.92,
                    "answerAllowed": True,
                },
                {
                    "factId": "outcome_awareness:latest_status",
                    "factKind": "outcome_awareness_status",
                    "sourceRole": "controller",
                    "sourceSurface": "outcome_awareness_surface",
                    "sourceRef": source_ref,
                    "text": (
                        f"Latest outcome class is {coerce_text(latest.get('outcomeClass')) or 'unknown'}; "
                        f"resultStatus={coerce_text(latest.get('resultStatus')) or 'unknown'}; "
                        f"validationStatus={coerce_text(latest.get('validationStatus')) or 'unknown'}."
                    ),
                    "freshnessClass": "fresh",
                    "confidence": 0.9,
                    "answerAllowed": True,
                },
                {
                    "factId": "outcome_awareness:introspection_boundary",
                    "factKind": "outcome_awareness_boundary",
                    "sourceRole": "controller",
                    "sourceSurface": "outcome_awareness_surface",
                    "sourceRef": source_ref,
                    "text": coerce_text(latest.get("authorityBoundary")) or "Outcome awareness is controller evidence, not sovereign speech or human phenomenology.",
                    "freshnessClass": "fresh",
                    "confidence": 1.0,
                    "answerAllowed": True,
                },
            ]
        )
        external_status = coerce_text(latest.get("externalVerificationStatus"))
        if external_status:
            facts.append(
                {
                    "factId": "outcome_awareness:external_verification_status",
                    "factKind": "external_verification_outcome_status",
                    "sourceRole": "controller",
                    "sourceSurface": "outcome_awareness_surface",
                    "sourceRef": source_ref,
                    "text": f"Latest external-reference verification outcome status is {external_status}.",
                    "freshnessClass": "fresh",
                    "confidence": 0.92,
                    "answerAllowed": True,
                }
            )
        writes = latest.get("writeResults") if isinstance(latest.get("writeResults"), list) else []
        if writes:
            write_bits = [
                f"{coerce_text(item.get('writerKey'))}:{coerce_text(item.get('status'))}:{coerce_text(item.get('writeId'))}"
                for item in writes[:4]
                if isinstance(item, dict)
            ]
            facts.append(
                {
                    "factId": "outcome_awareness:write_results",
                    "factKind": "outcome_awareness_write_results",
                    "sourceRole": "controller",
                    "sourceSurface": "outcome_awareness_surface",
                    "sourceRef": source_ref,
                    "text": "Latest outcome write receipts: " + "; ".join(bit for bit in write_bits if bit),
                    "freshnessClass": "fresh",
                    "confidence": 0.9,
                    "answerAllowed": True,
                }
            )
        ladder = latest.get("memoryDepthLadder") if isinstance(latest.get("memoryDepthLadder"), dict) else {}
        if ladder:
            facts.append(
                {
                    "factId": "outcome_awareness:memory_depth_ladder",
                    "factKind": "outcome_awareness_memory_depth_ladder",
                    "sourceRole": "controller",
                    "sourceSurface": "outcome_awareness_surface",
                    "sourceRef": source_ref,
                    "text": (
                        "Outcome memory depth ladder: "
                        f"layer0={normalize_preview(ladder.get('layer0_summary'), 140)}; "
                        f"layer1 refs={', '.join(coerce_string_list(ladder.get('layer1_structuredRefs'), max_items=4)) or 'none'}; "
                        f"layer2 exact refs={', '.join(coerce_string_list(ladder.get('layer2_exactSourceRefs'), max_items=4)) or 'none'}; "
                        f"layer3 policy={normalize_preview(ladder.get('layer3_rawRetrievalPolicy'), 160)}."
                    ),
                    "freshnessClass": "fresh",
                    "confidence": 0.88,
                    "answerAllowed": True,
                }
            )
    else:
        facts.append(
            {
                "factId": "outcome_awareness:limitation",
                "factKind": "surface_limitation",
                "sourceRole": "controller",
                "sourceSurface": "outcome_awareness_surface",
                "sourceRef": str(OUTCOME_AWARENESS_STATE_REL),
                "text": "No controller outcome-awareness record is available yet.",
                "freshnessClass": "missing",
                "confidence": 1.0,
                "answerAllowed": True,
            }
        )
    payload = {
        "surfaceId": "outcome_awareness_surface",
        "available": bool(latest),
        "freshnessClass": "fresh" if latest else "missing",
        "sourceStateRefs": [str(OUTCOME_AWARENESS_STATE_REL), str(OUTCOME_AWARENESS_EVENTS_REL)],
        "summary": normalize_preview(state.get("summary") or (facts[0].get("text") if facts else ""), 520),
        "facts": facts,
        "omittedRefs": ["outcome_awareness:recentOutcomes[1:]"] if len(state.get("recentOutcomes") or []) > 1 else [],
        "claimBoundary": "Outcome awareness is evidence-only and cannot own speech, semantic meaning, memory, doctrine, or action authority.",
    }
    payload["payloadSize"] = payload_size(payload)
    return payload
