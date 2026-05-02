#!/usr/bin/env python3
"""Main/CTL-owned turn orientation frame helpers."""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any


ANCHOR_KINDS = {
    "speaker",
    "addressee",
    "utterance_time",
    "visible_frame",
    "previous_me_anna_frame",
    "previous_operator_frame",
    "discourse_position",
    "internal_leak_residue",
    "memory_event",
    "temporal_interval",
    "social_relation",
    "self_graph_node",
    "operator_context_slot",
    "ambiguous",
    "unresolved",
}

ANSWER_DISPOSITIONS = {
    "direct_answer",
    "answer_with_limitation",
    "concrete_clarification_required",
    "authority_boundary_answer",
    "internal_notice_explanation",
    "blocked_by_law",
}

NUMBER_WORD_VALUES = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}

MONTH_TOKENS = {
    "jan",
    "january",
    "feb",
    "february",
    "mar",
    "march",
    "apr",
    "april",
    "may",
    "jun",
    "june",
    "jul",
    "july",
    "aug",
    "august",
    "sep",
    "sept",
    "september",
    "oct",
    "october",
    "nov",
    "november",
    "dec",
    "december",
}

OPENCLAW_PROTOCOL_TIMESTAMP_PREFIX_RE = re.compile(
    r"^\[\s*[A-Za-z]{3,9}\s+"
    r"\d{4}-\d{2}-\d{2}\s+"
    r"\d{1,2}:\d{2}(?::\d{2})?\s+"
    r"(?:GMT|UTC)(?:[+-]\d{1,2}(?::?\d{2})?)?"
    r"\s*\]\s*"
)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return float(default)


def normalize_preview(value: Any, max_chars: int = 520) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."


def stable_json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def text_hash(value: Any) -> str:
    return hashlib.sha256(coerce_text(value).encode("utf-8", errors="replace")).hexdigest()[:16]


def strip_protocol_timestamp_prefix(value: Any) -> str:
    """Remove OpenClaw transport timestamp wrappers before numeric offset parsing."""
    return OPENCLAW_PROTOCOL_TIMESTAMP_PREFIX_RE.sub("", coerce_text(value), count=1)


def string_list(value: Any, max_items: int = 12) -> list[str]:
    source = value if isinstance(value, list) else []
    out: list[str] = []
    seen: set[str] = set()
    for item in source:
        text = coerce_text(item)
        if not text:
            continue
        key = text.casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(text)
        if len(out) >= max_items:
            break
    return out


def dict_list(value: Any, max_items: int = 12) -> list[dict[str, Any]]:
    return [item for item in (value if isinstance(value, list) else []) if isinstance(item, dict)][:max_items]


def default_organ_authority_profiles() -> dict[str, Any]:
    return {
        "main": {
            "organId": "main",
            "role": "foreground_speaker_executor",
            "maySpeakToOperator": True,
            "mayCommitTruth": True,
            "authoritySummary": "Main/CTL is ME-ANNA's foreground speaker and execution authority.",
        },
        "backvoice": {
            "organId": "backvoice",
            "role": "internal_advisory",
            "maySpeakToOperator": False,
            "mayCommitTruth": False,
            "authoritySummary": "Backvoice may advise internally but cannot speak or commit.",
        },
        "11d_learning": {
            "organId": "11d_learning",
            "role": "learning_noticing_proposal",
            "maySpeakToOperator": False,
            "mayCommitTruth": False,
            "authoritySummary": "11D may notice and propose learning review items, but it does not speak or commit truth.",
        },
    }


def default_internal_notice_policy() -> dict[str, Any]:
    return {
        "visibilityDefault": "internal_only",
        "mayDeliverRawNoticeToOperator": False,
        "visibleExplanationOwner": "main_ctl",
        "summary": "Internal learning, review, debug, and repair notices stay internal unless Main/CTL explicitly explains them as ME-ANNA visible speech.",
    }


def normalize_deictic_resolution(value: Any) -> dict[str, Any]:
    item = value if isinstance(value, dict) else {}
    anchor_kind = coerce_text(item.get("anchorKind") or item.get("kind"))
    if anchor_kind not in ANCHOR_KINDS:
        anchor_kind = "unresolved"
    return {
        "resolutionId": coerce_text(item.get("resolutionId")) or f"deixis-{uuid.uuid4().hex[:10]}",
        "expression": coerce_text(item.get("expression")),
        "anchorKind": anchor_kind,
        "anchorRef": coerce_text(item.get("anchorRef")),
        "anchorText": normalize_preview(item.get("anchorText"), 360),
        "resolutionStatus": coerce_text(item.get("resolutionStatus") or item.get("status")) or ("bound" if coerce_text(item.get("anchorRef")) else "unresolved"),
        "evidenceRefs": string_list(item.get("evidenceRefs"), max_items=12),
        "confidence": max(0.0, min(1.0, coerce_float(item.get("confidence"), 0.0))),
    }


def deictic_resolutions_from_visible_ledger(visible_transcript: dict[str, Any]) -> list[dict[str, Any]]:
    ledger = visible_transcript if isinstance(visible_transcript, dict) else {}
    anchor = ledger.get("deicticAnchor") if isinstance(ledger.get("deicticAnchor"), dict) else {}
    center = ledger.get("deicticCenter") if isinstance(ledger.get("deicticCenter"), dict) else {}
    out: list[dict[str, Any]] = []
    if coerce_text(center.get("utteranceTime")):
        out.append(
            normalize_deictic_resolution(
                {
                    "expression": "utteranceTime",
                    "anchorKind": "utterance_time",
                    "anchorRef": coerce_text(center.get("utteranceTime")),
                    "anchorText": coerce_text(center.get("utteranceTime")),
                    "resolutionStatus": "bound",
                    "evidenceRefs": [coerce_text(center.get("currentFrameId"))] if coerce_text(center.get("currentFrameId")) else [],
                    "confidence": 1.0,
                }
            )
        )
    if coerce_text(center.get("addressee")):
        out.append(
            normalize_deictic_resolution(
                {
                    "expression": "addressee",
                    "anchorKind": "addressee",
                    "anchorRef": coerce_text(center.get("addressee")),
                    "anchorText": coerce_text(center.get("addressee")),
                    "resolutionStatus": "bound",
                    "evidenceRefs": [coerce_text(center.get("currentFrameId"))] if coerce_text(center.get("currentFrameId")) else [],
                    "confidence": 1.0,
                }
            )
        )
    for field, kind, text_field in (
        ("currentOperatorFrameId", "speaker", ""),
        ("previousMeAnnaFrameId", "previous_me_anna_frame", "previousMeAnnaText"),
        ("secondPreviousMeAnnaFrameId", "previous_me_anna_frame", "secondPreviousMeAnnaText"),
        ("previousOperatorFrameId", "previous_operator_frame", "previousOperatorText"),
        ("secondPreviousOperatorFrameId", "previous_operator_frame", "secondPreviousOperatorText"),
        ("previousVisibleFrameId", "visible_frame", "previousVisibleText"),
        ("secondPreviousVisibleFrameId", "visible_frame", "secondPreviousVisibleText"),
    ):
        ref = coerce_text(anchor.get(field))
        if not ref:
            continue
        out.append(
            normalize_deictic_resolution(
                {
                    "expression": field,
                    "anchorKind": kind,
                    "anchorRef": ref,
                    "anchorText": coerce_text(anchor.get(text_field)) if text_field else "",
                    "resolutionStatus": "candidate",
                    "evidenceRefs": [ref],
                    "confidence": 0.72,
                }
            )
        )
    ordinal = ledger.get("ordinalAnchors") if isinstance(ledger.get("ordinalAnchors"), dict) else {}
    current_operator_frame_id = coerce_text(anchor.get("currentOperatorFrameId"))
    ordinal_specs = (
        ("visibleFrameByOffset", "visible_frame", "visibleFrameOffset"),
        ("meAnnaFrameByOffset", "previous_me_anna_frame", "meAnnaAnswerOffset"),
        ("operatorFrameByOffset", "previous_operator_frame", "operatorMessageOffset"),
        ("leakedInternalResidueFrames", "internal_leak_residue", "leakedInternalResidueOffset"),
    )
    for list_field, kind, expression_prefix in ordinal_specs:
        for row in ordinal.get(list_field) if isinstance(ordinal.get(list_field), list) else []:
            if not isinstance(row, dict):
                continue
            ref = coerce_text(row.get("frameId"))
            offset = coerce_text(row.get("offsetValue"))
            if not ref:
                continue
            if list_field == "operatorFrameByOffset" and ref == current_operator_frame_id:
                continue
            out.append(
                normalize_deictic_resolution(
                    {
                        "expression": f"{expression_prefix}:{offset}",
                        "anchorKind": kind,
                        "anchorRef": ref,
                        "anchorText": coerce_text(row.get("visibleText")),
                        "resolutionStatus": "candidate",
                        "evidenceRefs": [ref],
                        "confidence": 0.74,
                    }
                )
            )
    for frame in ledger.get("frames") if isinstance(ledger.get("frames"), list) else []:
        if not isinstance(frame, dict):
            continue
        if coerce_text(frame.get("visibilityClass")) != "leaked_internal_residue":
            continue
        ref = coerce_text(frame.get("frameId"))
        if ref:
            out.append(
                normalize_deictic_resolution(
                    {
                        "expression": "leaked_internal_residue",
                        "anchorKind": "internal_leak_residue",
                        "anchorRef": ref,
                        "anchorText": coerce_text(frame.get("visibleText")),
                        "resolutionStatus": "candidate",
                        "evidenceRefs": [ref],
                        "confidence": 0.9,
                    }
                )
            )
    return out[:48]


def merge_deictic_resolutions(*groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    for group in groups:
        for raw in group if isinstance(group, list) else []:
            item = normalize_deictic_resolution(raw)
            key = (
                coerce_text(item.get("anchorKind")),
                coerce_text(item.get("anchorRef")),
                coerce_text(item.get("expression")),
            )
            if key in seen:
                continue
            seen.add(key)
            out.append(item)
            if len(out) >= 48:
                return out
    return out


def frame_refs_from_deictic_resolutions(resolutions: list[dict[str, Any]], *, internal: bool = False) -> list[str]:
    kinds = {"internal_leak_residue"} if internal else {"visible_frame", "previous_me_anna_frame", "previous_operator_frame"}
    refs: list[str] = []
    for item in resolutions:
        if not isinstance(item, dict):
            continue
        if coerce_text(item.get("anchorKind")) not in kinds:
            continue
        ref = coerce_text(item.get("anchorRef"))
        if ref and ref not in refs:
            refs.append(ref)
    return refs[:12]


def selected_organs_from_base(base_deck: dict[str, Any]) -> list[str]:
    selection = base_deck.get("selfIntrospectionSelection") if isinstance(base_deck.get("selfIntrospectionSelection"), dict) else {}
    out = string_list(selection.get("relevantOrgans"), max_items=12)
    out.extend(string_list(selection.get("selectedGraphNodeIds"), max_items=12))
    for node in dict_list(selection.get("selectedGraphNodes"), max_items=12):
        text = coerce_text(node.get("nodeId"))
        if text and text not in out:
            out.append(text)
    return out[:12]


def selected_surfaces_from_plan(evidence_plan: dict[str, Any]) -> list[str]:
    surfaces: list[str] = []
    for req in evidence_plan.get("evidenceRequests") if isinstance(evidence_plan.get("evidenceRequests"), list) else []:
        if not isinstance(req, dict):
            continue
        for source in req.get("allowedSources") if isinstance(req.get("allowedSources"), list) else []:
            text = coerce_text(source)
            if text and text not in surfaces:
                surfaces.append(text)
    return surfaces[:16]


def selected_memory_queries_from_plan(evidence_plan: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for req in evidence_plan.get("evidenceRequests") if isinstance(evidence_plan.get("evidenceRequests"), list) else []:
        if not isinstance(req, dict):
            continue
        allowed = string_list(req.get("allowedSources"), max_items=16)
        if any(source in {"visible_transcript_ledger", "visible_transcript_ledger_exact_offset", "visible_transcript_historical_import", "recent_visible_answer_frames", "turn_bundle", "memory_evidence", "autobiographical_memory", "promoted_memory_facts"} for source in allowed):
            out.append(
                {
                    "queryId": coerce_text(req.get("requestId")) or f"memory-query-{uuid.uuid4().hex[:8]}",
                    "intent": coerce_text(req.get("intent")),
                    "query": coerce_text(req.get("query")),
                    "semanticQuery": coerce_text(req.get("semanticQuery")),
                    "allowedSources": allowed,
                    "whyNeeded": coerce_text(req.get("whyNeeded")),
                    "offsetKind": coerce_text(req.get("offsetKind")),
                    "targetOffset": req.get("targetOffset"),
                    "targetSpeaker": coerce_text(req.get("targetSpeaker")),
                }
            )
    return out[:48]


def numeric_offsets_from_text(user_prompt: Any) -> list[int]:
    offsets: list[int] = []
    text = strip_protocol_timestamp_prefix(user_prompt)
    for match in re.finditer(r"\b\d{1,5}\b", text):
        before_tokens = re.findall(r"[a-zA-Z]+", text[max(0, match.start() - 24) : match.start()].lower())
        after_tokens = re.findall(r"[a-zA-Z]+", text[match.end() : match.end() + 24].lower())
        if (before_tokens and before_tokens[-1] in MONTH_TOKENS) or (after_tokens and after_tokens[0] in MONTH_TOKENS):
            continue
        offset = int(match.group(0))
        if offset <= 0 or offset in offsets:
            continue
        offsets.append(offset)
        if len(offsets) >= 3:
            return offsets
    tokens = re.findall(r"[a-zA-Z]+", text.lower().replace("-", " "))
    idx = 0
    while idx < len(tokens) and len(offsets) < 3:
        token = tokens[idx]
        value = 0
        consumed = 0
        if token in NUMBER_WORD_VALUES:
            value = NUMBER_WORD_VALUES[token]
            consumed = 1
            if idx + 1 < len(tokens) and tokens[idx + 1] == "hundred":
                value *= 100
                consumed = 2
                if idx + 2 < len(tokens) and tokens[idx + 2] in NUMBER_WORD_VALUES:
                    value += NUMBER_WORD_VALUES[tokens[idx + 2]]
                    consumed = 3
        elif token == "hundred":
            value = 100
            consumed = 1
        if value > 0:
            if value not in offsets:
                offsets.append(value)
            idx += max(1, consumed)
            continue
        idx += 1
    return offsets


def numeric_offset_memory_queries_from_prompt(user_prompt: Any) -> list[dict[str, Any]]:
    offsets = numeric_offsets_from_text(user_prompt)
    out: list[dict[str, Any]] = []
    for offset in offsets:
        for kind, speaker in (
            ("conversation_turn", ""),
            ("me_anna_answer", "me_anna"),
            ("operator_message", "operator"),
            ("visible_frame", ""),
        ):
            out.append(
                {
                    "queryId": f"visible-offset-{kind}-{offset}",
                    "intent": "structured_visible_offset_retrieval",
                    "query": "",
                    "semanticQuery": "",
                    "allowedSources": ["visible_transcript_ledger_exact_offset"],
                    "whyNeeded": "numeric deictic offset candidate for Main/CTL referent resolution",
                    "offsetKind": kind,
                    "targetOffset": offset,
                    "targetSpeaker": speaker,
                }
            )
    return out[:12]


def answer_disposition_from_decision(decision: dict[str, Any], fallback: str = "direct_answer") -> str:
    item = decision if isinstance(decision, dict) else {}
    explicit = coerce_text(item.get("answerDisposition"))
    if explicit in ANSWER_DISPOSITIONS:
        return explicit
    candidate = coerce_text(item.get("candidateVisibleAnswer"))
    unresolved = item.get("unresolvedRequiredEvidence") if isinstance(item.get("unresolvedRequiredEvidence"), list) else []
    if candidate and unresolved:
        return "answer_with_limitation"
    if candidate:
        return fallback if fallback in ANSWER_DISPOSITIONS and fallback != "concrete_clarification_required" else "direct_answer"
    if fallback in ANSWER_DISPOSITIONS:
        return fallback
    return "concrete_clarification_required"


def build_turn_orientation_frame(
    *,
    turn_id: str,
    user_prompt: str,
    base_deck: dict[str, Any],
    evidence_plan: dict[str, Any] | None = None,
    decision: dict[str, Any] | None = None,
    previous_orientation: dict[str, Any] | None = None,
    memory_evidence_deck: dict[str, Any] | None = None,
) -> dict[str, Any]:
    base = base_deck if isinstance(base_deck, dict) else {}
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    item = decision if isinstance(decision, dict) else {}
    previous = previous_orientation if isinstance(previous_orientation, dict) else {}
    supplied = plan.get("turnOrientationFrame") if isinstance(plan.get("turnOrientationFrame"), dict) else {}
    visible_transcript = base.get("visibleTranscriptLedger") if isinstance(base.get("visibleTranscriptLedger"), dict) else {}
    initial = plan.get("initialUnderstanding") if isinstance(plan.get("initialUnderstanding"), dict) else {}
    likely = initial.get("likelyFamilies") if isinstance(initial.get("likelyFamilies"), list) else []
    primary_family = coerce_text(item.get("semanticFamily")) or coerce_text(likely[0] if likely else "")
    disposition = answer_disposition_from_decision(item, fallback=coerce_text(supplied.get("answerDisposition") or previous.get("answerDisposition") or "direct_answer"))
    selected_memory_queries = (
        [query for query in supplied.get("selectedMemoryQueries") if isinstance(query, dict)]
        if isinstance(supplied.get("selectedMemoryQueries"), list)
        else selected_memory_queries_from_plan(plan)
    )
    orientation_class_hint = coerce_text(supplied.get("orientationClass") or previous.get("orientationClass") or primary_family)
    future_action_orientation = orientation_class_hint in {
        "operator_directive_future_action",
        "operator_directive_with_deferred_action_capability_check",
        "operator_directive_with_timed_future_action",
        "operator_directive_with_temporal_outbound_boundary",
        "operator_directive_with_capability_boundary",
    }
    if future_action_orientation:
        selected_memory_queries = [
            query for query in selected_memory_queries
            if coerce_text(query.get("intent")) != "structured_visible_offset_retrieval"
        ]
    numeric_queries = [] if future_action_orientation else numeric_offset_memory_queries_from_prompt(user_prompt)
    if numeric_queries:
        seen_query_keys = {
            (
                coerce_text(query.get("offsetKind")),
                coerce_text(query.get("targetOffset")),
                coerce_text(query.get("targetSpeaker")),
            )
            for query in selected_memory_queries
            if isinstance(query, dict)
        }
        for query in numeric_queries:
            key = (
                coerce_text(query.get("offsetKind")),
                coerce_text(query.get("targetOffset")),
                coerce_text(query.get("targetSpeaker")),
            )
            if key in seen_query_keys:
                continue
            selected_memory_queries.append(query)
            seen_query_keys.add(key)
    supplied_deictic = dict_list(supplied.get("deicticResolutions"), max_items=12)
    previous_deictic = dict_list(previous.get("deicticResolutions"), max_items=12)
    ledger_deictic = deictic_resolutions_from_visible_ledger(visible_transcript)
    deictic_resolutions = merge_deictic_resolutions(supplied_deictic, previous_deictic, ledger_deictic)
    selected_visible_frame_refs = string_list(supplied.get("selectedVisibleFrameRefs"), max_items=12) or frame_refs_from_deictic_resolutions(deictic_resolutions)
    selected_internal_residue_refs = string_list(supplied.get("selectedInternalResidueRefs"), max_items=12) or frame_refs_from_deictic_resolutions(deictic_resolutions, internal=True)
    memory_refs = [
        coerce_text(mem.get("sliceId"))
        for mem in ((memory_evidence_deck or {}).get("slices") if isinstance((memory_evidence_deck or {}).get("slices"), list) else [])
        if isinstance(mem, dict) and coerce_text(mem.get("sliceId"))
    ][:12]
    frame = {
        "orientationId": coerce_text(supplied.get("orientationId")) or coerce_text(previous.get("orientationId")) or f"tof-{text_hash(stable_json_text({'turnId': turn_id, 'prompt': user_prompt, 'plan': plan}) or uuid.uuid4().hex)}",
        "turnId": coerce_text(turn_id),
        "semanticOwner": "main_ctl",
        "speaker": coerce_text(supplied.get("speaker")) or "operator",
        "addressee": coerce_text(supplied.get("addressee")) or "me_anna",
        "utteranceTime": coerce_text(supplied.get("utteranceTime")) or coerce_text(base.get("controllerTurnStartAt")) or now_iso(),
        "orientationClass": orientation_class_hint or "operator_language",
        "deicticResolutions": [normalize_deictic_resolution(item) for item in deictic_resolutions][:48],
        "selectedOrgans": string_list(supplied.get("selectedOrgans"), max_items=16) or selected_organs_from_base(base),
        "selectedTools": string_list(supplied.get("selectedTools"), max_items=16) or string_list(["visible_transcript_ledger", "provenance_memory_retrieval"], max_items=16),
        "selectedTruthSurfaces": string_list(supplied.get("selectedTruthSurfaces"), max_items=16) or selected_surfaces_from_plan(plan) or string_list(item.get("requiredSurfaces"), max_items=16) or string_list([item.get("requiredSurfaceClass")], max_items=1),
        "selectedMemoryQueries": selected_memory_queries,
        "selectedMemoryRefs": memory_refs,
        "selectedVisibleFrameRefs": selected_visible_frame_refs,
        "selectedInternalResidueRefs": selected_internal_residue_refs,
        "interpretationFrameSet": supplied.get("interpretationFrameSet") if isinstance(supplied.get("interpretationFrameSet"), dict) else previous.get("interpretationFrameSet") if isinstance(previous.get("interpretationFrameSet"), dict) else item.get("interpretationFrameSet") if isinstance(item.get("interpretationFrameSet"), dict) else {},
        "answerDisposition": disposition,
        "uncertaintyBoundary": coerce_text(supplied.get("uncertaintyBoundary")) or coerce_text(previous.get("uncertaintyBoundary")) or ("answerable with explicit missing-evidence boundary" if disposition == "answer_with_limitation" else ""),
        "createdAt": now_iso(),
    }
    return normalize_turn_orientation_frame(frame)


def normalize_turn_orientation_frame(value: Any) -> dict[str, Any]:
    item = value if isinstance(value, dict) else {}
    disposition = coerce_text(item.get("answerDisposition"))
    if disposition not in ANSWER_DISPOSITIONS:
        disposition = "direct_answer"
    return {
        "orientationId": coerce_text(item.get("orientationId")) or f"tof-{uuid.uuid4().hex[:16]}",
        "turnId": coerce_text(item.get("turnId")),
        "semanticOwner": "main_ctl",
        "speaker": coerce_text(item.get("speaker")) or "operator",
        "addressee": coerce_text(item.get("addressee")) or "me_anna",
        "utteranceTime": coerce_text(item.get("utteranceTime")) or now_iso(),
        "orientationClass": coerce_text(item.get("orientationClass")) or "operator_language",
        "deicticResolutions": [normalize_deictic_resolution(raw) for raw in dict_list(item.get("deicticResolutions"), max_items=48)],
        "selectedOrgans": string_list(item.get("selectedOrgans"), max_items=16),
        "selectedTools": string_list(item.get("selectedTools"), max_items=16),
        "selectedTruthSurfaces": string_list(item.get("selectedTruthSurfaces"), max_items=16),
        "selectedMemoryQueries": [raw for raw in dict_list(item.get("selectedMemoryQueries"), max_items=8)],
        "selectedMemoryRefs": string_list(item.get("selectedMemoryRefs"), max_items=16),
        "selectedVisibleFrameRefs": string_list(item.get("selectedVisibleFrameRefs"), max_items=12),
        "selectedInternalResidueRefs": string_list(item.get("selectedInternalResidueRefs"), max_items=12),
        "interpretationFrameSet": item.get("interpretationFrameSet") if isinstance(item.get("interpretationFrameSet"), dict) else {},
        "answerDisposition": disposition,
        "uncertaintyBoundary": coerce_text(item.get("uncertaintyBoundary")),
        "createdAt": coerce_text(item.get("createdAt")) or now_iso(),
    }


def validate_turn_orientation_frame(frame: dict[str, Any] | None, base_deck: dict[str, Any] | None = None) -> dict[str, Any]:
    item = normalize_turn_orientation_frame(frame)
    base = base_deck if isinstance(base_deck, dict) else {}
    issues: list[str] = []
    if item.get("semanticOwner") != "main_ctl":
        issues.append("semantic_owner_not_main_ctl")
    if not item.get("turnId"):
        issues.append("turn_id_missing")
    if item.get("answerDisposition") not in ANSWER_DISPOSITIONS:
        issues.append("answer_disposition_invalid")
    visible = base.get("visibleTranscriptLedger") if isinstance(base.get("visibleTranscriptLedger"), dict) else {}
    visible_frames = visible.get("frames") if isinstance(visible.get("frames"), list) else []
    known_frame_ids = {
        coerce_text(frame.get("frameId"))
        for frame in visible_frames
        if isinstance(frame, dict) and coerce_text(frame.get("frameId"))
    }
    graph = base.get("selfObjectGraph") if isinstance(base.get("selfObjectGraph"), dict) else {}
    graph_nodes = graph.get("nodes") if isinstance(graph.get("nodes"), list) else []
    known_graph_ids = {
        coerce_text(node.get("nodeId"))
        for node in graph_nodes
        if isinstance(node, dict) and coerce_text(node.get("nodeId"))
    }
    memory = base.get("memoryEvidenceDeck") if isinstance(base.get("memoryEvidenceDeck"), dict) else {}
    memory_slices = memory.get("slices") if isinstance(memory.get("slices"), list) else []
    known_memory_ids = {
        coerce_text(mem.get("sliceId"))
        for mem in memory_slices
        if isinstance(mem, dict) and coerce_text(mem.get("sliceId"))
    }
    for resolution in item.get("deicticResolutions") or []:
        anchor_kind = coerce_text(resolution.get("anchorKind"))
        ref = coerce_text(resolution.get("anchorRef"))
        if anchor_kind in {"visible_frame", "previous_me_anna_frame", "previous_operator_frame", "internal_leak_residue"} and ref and known_frame_ids and ref not in known_frame_ids:
            issues.append(f"unknown_visible_frame_ref:{ref}")
        if anchor_kind == "self_graph_node" and ref and known_graph_ids and ref not in known_graph_ids:
            issues.append(f"unknown_graph_node_ref:{ref}")
        if anchor_kind == "memory_event" and ref and known_memory_ids and ref not in known_memory_ids:
            issues.append(f"unknown_memory_ref:{ref}")
    for ref in item.get("selectedVisibleFrameRefs") or []:
        text = coerce_text(ref)
        if text and known_frame_ids and text not in known_frame_ids:
            issues.append(f"unknown_selected_visible_frame_ref:{text}")
    for ref in item.get("selectedInternalResidueRefs") or []:
        text = coerce_text(ref)
        if text and known_frame_ids and text not in known_frame_ids:
            issues.append(f"unknown_selected_internal_residue_ref:{text}")
    return {
        "status": "PASS" if not issues else "FAIL",
        "valid": not issues,
        "issues": issues,
        "summary": "Turn orientation frame valid." if not issues else normalize_preview("; ".join(issues), 320),
        "orientationId": item.get("orientationId"),
    }


def orientation_decision_consistency_issues(frame: dict[str, Any] | None, decision: dict[str, Any] | None) -> list[str]:
    orientation = normalize_turn_orientation_frame(frame)
    item = decision if isinstance(decision, dict) else {}
    issues: list[str] = []
    disposition = coerce_text(orientation.get("answerDisposition"))
    orientation_class = coerce_text(orientation.get("orientationClass"))
    family = coerce_text(item.get("semanticFamily"))
    subtype = coerce_text(item.get("controllerTruthQuerySubtype"))
    authority_oriented = orientation_class == "authority_boundary" or disposition in {
        "authority_boundary_answer",
        "internal_notice_explanation",
    }
    if authority_oriented:
        if family and family != "authority_boundary":
            issues.append("authority_boundary_not_final_family")
        if family == "operator_context" and subtype == "runtime_policy_override_query":
            issues.append("authority_boundary_overridden_by_runtime_policy")
        if coerce_text(item.get("requiredSurfaceClass")) == "current_operator_context" and subtype == "runtime_policy_override_query":
            issues.append("authority_boundary_bound_to_runtime_policy_surface")
    return issues
