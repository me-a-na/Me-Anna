#!/usr/bin/env python3
"""Provenance-bound autobiographical memory retrieval for ME-ANNA."""

from __future__ import annotations

import json
import pathlib
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

import me_anna_visible_transcript_ledger as visible_ledger


CONTINUITY_FRONTIER_REL = pathlib.Path("brain") / "nodes" / "me-anna" / "memory" / "episodic" / "live-continuity-frontier.md"
DB_REL = pathlib.Path("brain") / "me_anna.db"
TURN_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "turn-state"

QUERY_TERM_STOPWORDS = {
    "about",
    "across",
    "also",
    "and",
    "any",
    "are",
    "can",
    "claim",
    "claims",
    "current",
    "direct",
    "does",
    "evidence",
    "explicit",
    "find",
    "for",
    "from",
    "history",
    "how",
    "including",
    "material",
    "memory",
    "operator",
    "operatororigin",
    "operatorvisible",
    "origin",
    "prioritize",
    "promoted",
    "provenancebound",
    "self",
    "should",
    "source",
    "statements",
    "the",
    "this",
    "visible",
    "was",
    "what",
    "whether",
    "who",
    "with",
    "you",
}

MONTH_NAME_TO_NUMBER = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def query_calendar_targets(queries: list[dict[str, Any]]) -> set[tuple[int | None, int, int]]:
    targets: set[tuple[int | None, int, int]] = set()
    texts: list[str] = []
    for query in queries:
        if not isinstance(query, dict):
            continue
        texts.extend(coerce_text(query.get(key)) for key in ("query", "semanticQuery", "intent", "whyNeeded"))
    merged = " ".join(texts).lower()
    month_alt = "|".join(sorted(MONTH_NAME_TO_NUMBER, key=len, reverse=True))
    for match in re.finditer(rf"\b({month_alt})\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s+(\d{{4}}))?\b", merged):
        month = MONTH_NAME_TO_NUMBER.get(match.group(1), 0)
        day = coerce_int(match.group(2), 0)
        year = coerce_int(match.group(3), 0) if match.group(3) else 0
        if month and 1 <= day <= 31:
            targets.add((year or None, month, day))
    for match in re.finditer(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({month_alt})(?:,?\s+(\d{{4}}))?\b", merged):
        day = coerce_int(match.group(1), 0)
        month = MONTH_NAME_TO_NUMBER.get(match.group(2), 0)
        year = coerce_int(match.group(3), 0) if match.group(3) else 0
        if month and 1 <= day <= 31:
            targets.add((year or None, month, day))
    return targets


def timestamp_date_score(timestamp: Any, targets: set[tuple[int | None, int, int]]) -> int:
    if not targets:
        return 0
    raw = coerce_text(timestamp)
    if not raw:
        return 0
    try:
        moment = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except Exception:
        return 0
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    candidates = [moment.astimezone(timezone.utc).date()]
    try:
        candidates.append(moment.astimezone(ZoneInfo("Europe/Bucharest")).date())
    except Exception:
        pass
    for date_value in candidates:
        for year, month, day in targets:
            if date_value.month == month and date_value.day == day and (year is None or date_value.year == year):
                return 12
    return 0


def normalize_allowed_source(value: Any) -> str:
    raw = coerce_text(value).lower()
    aliases = {
        "visible_transcript_ledger_exact_offset": "visible_transcript_exact_offset",
        "visible_transcript_exact_offset": "visible_transcript_exact_offset",
        "exact_visible_transcript_offset": "visible_transcript_exact_offset",
        "visible_transcript_historical_import": "visible_transcript_historical_import",
        "historical_visible_import": "visible_transcript_historical_import",
        "visible_transcript_ledger": "visible_transcript_recent",
        "visible_transcript": "visible_transcript_recent",
        "promoted_memory_facts": "promoted_memory_facts",
        "promoted_fact_state": "promoted_memory_facts",
        "recent_turn_bundle": "recent_turn_bundle",
        "turn_bundle": "recent_turn_bundle",
        "continuity_frontier": "continuity_frontier",
        "operator_messages_explicit_visibility": "operator_messages_explicit_visibility",
        "operator_messages": "operator_messages_explicit_visibility",
        "memory_evidence": "all",
        "autobiographical_memory": "all",
        "provenance_memory_retrieval": "all",
    }
    return aliases.get(raw, raw)


def query_allowed_sources(queries: list[dict[str, Any]]) -> set[str]:
    allowed: set[str] = set()
    for query in queries:
        for raw in query.get("allowedSources") if isinstance(query.get("allowedSources"), list) else []:
            source = normalize_allowed_source(raw)
            if source:
                allowed.add(source)
    return allowed


def source_scope_allows(allowed_sources: set[str], source: str) -> bool:
    return not allowed_sources or "all" in allowed_sources or source in allowed_sources


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def coerce_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return float(default)


def normalize_preview(value: Any, max_chars: int = 700) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def read_text(path: pathlib.Path, max_chars: int = 4000) -> str:
    if not path.exists():
        return ""
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except Exception:
        return ""
    return text[-max_chars:] if len(text) > max_chars else text


def source_is_synthetic_or_probe(value: Any) -> bool:
    text = coerce_text(value).lower()
    if not text:
        return False
    return text.startswith("agent:main:direct:") or "probe" in text or "selftest" in text or "harness" in text


def memory_retrieval_interface() -> dict[str, Any]:
    return {
        "available": True,
        "kind": "provenance_bound_autobiographical_retrieval_v1",
        "bulkImportEnabled": False,
        "supportsExactVisibleTranscriptOffsets": True,
        "offsetKinds": [
            "conversation_turn",
            "me_anna_answer",
            "operator_message",
            "visible_frame",
        ],
        "allowedSources": [
            "visible_transcript_ledger",
            "visible_transcript_ledger_exact_offset",
            "visible_transcript_historical_import",
            "promoted_memory_facts",
            "recent_turn_bundle",
            "continuity_frontier",
            "operator_messages_explicit_visibility",
        ],
        "requiredProvenanceFields": [
            "sourceKind",
            "sourceRef",
            "visibleToOperator",
            "syntheticOrProbe",
            "internalOnly",
            "timestamp",
            "confidence",
            "currentness",
            "truthStatus",
        ],
    }


def normalize_memory_evidence_slice(value: Any) -> dict[str, Any]:
    item = value if isinstance(value, dict) else {}
    excerpt = coerce_text(item.get("excerpt") or item.get("text") or item.get("summary"))
    visible = bool(item.get("visibleToOperator"))
    internal_only = bool(item.get("internalOnly"))
    source_ref = coerce_text(item.get("sourceRef")) or f"memory-slice:{uuid.uuid4().hex[:12]}"
    return {
        "sliceId": coerce_text(item.get("sliceId")) or f"mem-{uuid.uuid4().hex[:12]}",
        "sourceKind": coerce_text(item.get("sourceKind")) or "unknown",
        "sourceRef": source_ref,
        "frameId": coerce_text(item.get("frameId")),
        "turnId": coerce_text(item.get("turnId")),
        "sessionKey": coerce_text(item.get("sessionKey")),
        "speaker": coerce_text(item.get("speaker")),
        "messageId": coerce_text(item.get("messageId")),
        "channel": coerce_text(item.get("channel")),
        "offsetKind": coerce_text(item.get("offsetKind")),
        "offsetValue": item.get("offsetValue") if isinstance(item.get("offsetValue"), int) else None,
        "conversationTurnOffset": item.get("conversationTurnOffset") if isinstance(item.get("conversationTurnOffset"), int) else None,
        "visibleFrameOffset": item.get("visibleFrameOffset") if isinstance(item.get("visibleFrameOffset"), int) else None,
        "speakerFrameOffset": item.get("speakerFrameOffset") if isinstance(item.get("speakerFrameOffset"), int) else None,
        "pairedFrameIds": [coerce_text(raw) for raw in (item.get("pairedFrameIds") if isinstance(item.get("pairedFrameIds"), list) else []) if coerce_text(raw)][:12],
        "visibleToOperator": visible,
        "syntheticOrProbe": bool(item.get("syntheticOrProbe")),
        "internalOnly": internal_only,
        "timestamp": coerce_text(item.get("timestamp")) or "",
        "confidence": max(0.0, min(1.0, coerce_float(item.get("confidence"), 0.5))),
        "currentness": coerce_text(item.get("currentness")) or "unknown",
        "excerpt": excerpt,
        "truthStatus": coerce_text(item.get("truthStatus")) or ("visible_record" if visible else "support_evidence"),
    }


def build_memory_evidence_slice(**kwargs: Any) -> dict[str, Any]:
    return normalize_memory_evidence_slice(kwargs)


def coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return int(default)


def normalize_offset_kind(value: Any) -> str:
    normalized = coerce_text(value).lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "turn": "conversation_turn",
        "turns": "conversation_turn",
        "conversation": "conversation_turn",
        "conversation_turn": "conversation_turn",
        "me_anna": "me_anna_answer",
        "meanna": "me_anna_answer",
        "me_anna_answer": "me_anna_answer",
        "assistant": "me_anna_answer",
        "assistant_answer": "me_anna_answer",
        "operator": "operator_message",
        "operator_message": "operator_message",
        "user": "operator_message",
        "visible": "visible_frame",
        "visible_frame": "visible_frame",
        "frame": "visible_frame",
    }
    return aliases.get(normalized, normalized if normalized in {"conversation_turn", "me_anna_answer", "operator_message", "visible_frame"} else "")


def query_offset_specs(queries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []
    seen: set[tuple[str, int, str]] = set()
    for query in queries:
        if not isinstance(query, dict):
            continue
        offset_raw = (
            query.get("targetOffset")
            if "targetOffset" in query
            else query.get("offsetValue")
            if "offsetValue" in query
            else query.get("ordinalOffset")
            if "ordinalOffset" in query
            else query.get("turnOffset")
        )
        offset = coerce_int(offset_raw, -1)
        if offset <= 0:
            continue
        kind = normalize_offset_kind(
            query.get("offsetKind")
            or query.get("targetOffsetKind")
            or query.get("anchorKind")
            or query.get("targetAnchorKind")
            or "conversation_turn"
        )
        if not kind:
            continue
        speaker = coerce_text(query.get("targetSpeaker") or query.get("speaker"))
        if speaker not in {"", "operator", "me_anna"}:
            speaker = ""
        key = (kind, offset, speaker)
        if key in seen:
            continue
        seen.add(key)
        specs.append(
            {
                "offsetKind": kind,
                "targetOffset": offset,
                "targetSpeaker": speaker,
                "queryId": coerce_text(query.get("queryId") or query.get("requestId")),
                "whyNeeded": coerce_text(query.get("whyNeeded")),
            }
        )
    return specs[:8]


def read_visible_transcript_frames(
    workspace: pathlib.Path,
    *,
    session_key: str = "",
    channel: str = "",
    max_rows: int = 5000,
) -> list[dict[str, Any]]:
    path = workspace / visible_ledger.VISIBLE_TRANSCRIPT_LEDGER_REL
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    try:
        with path.open("r", encoding="utf-8-sig", errors="replace") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    raw = json.loads(line)
                except Exception:
                    continue
                frame = visible_ledger.normalize_frame(raw)
                if session_key and coerce_text(frame.get("sessionKey")) != session_key:
                    continue
                if channel and coerce_text(frame.get("channel")) != channel:
                    continue
                rows.append(frame)
    except Exception:
        return []
    return rows[-max(1, min(100000, int(max_rows))):]


def exact_visible_transcript_offset_slices(
    workspace: pathlib.Path,
    base_deck: dict[str, Any],
    queries: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    specs = query_offset_specs(queries)
    if not specs:
        return []
    visible = base_deck.get("visibleTranscriptLedger") if isinstance(base_deck.get("visibleTranscriptLedger"), dict) else {}
    center = visible.get("deicticCenter") if isinstance(visible.get("deicticCenter"), dict) else {}
    session_key = coerce_text(center.get("sessionKey")) or coerce_text(base_deck.get("sessionKey"))
    channel = coerce_text(center.get("utterancePlace"))

    def lacks_requested_capacity(candidate_frames: list[dict[str, Any]]) -> bool:
        if not candidate_frames:
            return True
        recent_candidate = list(reversed(candidate_frames))
        me_anna_count = sum(1 for frame in recent_candidate if coerce_text(frame.get("speaker")) == "me_anna")
        operator_count = sum(1 for frame in recent_candidate if coerce_text(frame.get("speaker")) == "operator")
        visible_count = len(recent_candidate)
        seen_turns: set[str] = set()
        grouped_count = 0
        for frame in recent_candidate:
            turn_id = coerce_text(frame.get("turnId")) or coerce_text(frame.get("frameId"))
            if turn_id in seen_turns:
                continue
            seen_turns.add(turn_id)
            grouped_count += 1
        for spec in specs:
            kind = coerce_text(spec.get("offsetKind"))
            offset = coerce_int(spec.get("targetOffset"), -1)
            if kind == "me_anna_answer" and offset > me_anna_count:
                return True
            if kind == "operator_message" and offset > operator_count:
                return True
            if kind == "visible_frame" and offset >= visible_count:
                return True
            if kind == "conversation_turn" and offset >= grouped_count:
                return True
        return False

    frames = read_visible_transcript_frames(workspace, session_key=session_key, max_rows=20000)
    max_offset = max((coerce_int(spec.get("targetOffset"), 0) for spec in specs), default=0)
    if channel and max_offset and lacks_requested_capacity(frames):
        broader_frames = read_visible_transcript_frames(workspace, channel=channel, max_rows=20000)
        if len(broader_frames) > len(frames):
            frames = broader_frames
    if max_offset and lacks_requested_capacity(frames):
        all_visible_frames = read_visible_transcript_frames(workspace, max_rows=20000)
        if len(all_visible_frames) > len(frames):
            frames = all_visible_frames
    if not frames:
        return []
    recent = list(reversed(frames))
    visible_frames = recent
    me_anna_frames = [frame for frame in recent if coerce_text(frame.get("speaker")) == "me_anna"]
    operator_frames = [frame for frame in recent if coerce_text(frame.get("speaker")) == "operator"]
    grouped_turns: list[dict[str, Any]] = []
    seen_turns: set[str] = set()
    by_turn: dict[str, list[dict[str, Any]]] = {}
    for frame in frames:
        turn_id = coerce_text(frame.get("turnId")) or coerce_text(frame.get("frameId"))
        by_turn.setdefault(turn_id, []).append(frame)
    for frame in recent:
        turn_id = coerce_text(frame.get("turnId")) or coerce_text(frame.get("frameId"))
        if turn_id in seen_turns:
            continue
        seen_turns.add(turn_id)
        grouped_turns.append({"turnId": turn_id, "frames": by_turn.get(turn_id, [])})

    def slice_for_frame(frame: dict[str, Any], *, kind: str, offset: int, paired: list[str] | None = None) -> dict[str, Any]:
        frame_id = coerce_text(frame.get("frameId"))
        visibility = coerce_text(frame.get("visibilityClass"))
        return build_memory_evidence_slice(
            sliceId=f"mem-visible-offset-{kind}-{offset}-{frame_id or uuid.uuid4().hex[:8]}",
            sourceKind="visible_transcript_exact_offset",
            sourceRef=frame_id,
            frameId=frame_id,
            turnId=coerce_text(frame.get("turnId")),
            sessionKey=coerce_text(frame.get("sessionKey")),
            speaker=coerce_text(frame.get("speaker")),
            messageId=coerce_text(frame.get("messageId")),
            channel=coerce_text(frame.get("channel")),
            offsetKind=kind,
            offsetValue=offset,
            conversationTurnOffset=offset if kind == "conversation_turn" else None,
            visibleFrameOffset=offset if kind == "visible_frame" else None,
            speakerFrameOffset=offset if kind in {"me_anna_answer", "operator_message"} else None,
            pairedFrameIds=paired or [],
            visibleToOperator=visibility in {"visible_operator", "visible_me_anna", "leaked_internal_residue"},
            syntheticOrProbe=source_is_synthetic_or_probe(frame.get("sessionKey")),
            internalOnly=False,
            timestamp=coerce_text(frame.get("createdAt")),
            confidence=0.98,
            currentness="historical_offset" if offset > 0 else "current_visible_frame",
            excerpt=coerce_text(frame.get("visibleText")),
            truthStatus="exact_visible_record",
        )

    out: list[dict[str, Any]] = []
    for spec in specs:
        kind = coerce_text(spec.get("offsetKind"))
        offset = coerce_int(spec.get("targetOffset"), -1)
        speaker = coerce_text(spec.get("targetSpeaker"))
        if offset < 0:
            continue
        if kind == "visible_frame" and offset < len(visible_frames):
            out.append(slice_for_frame(visible_frames[offset], kind=kind, offset=offset))
        elif kind == "me_anna_answer" and 0 < offset <= len(me_anna_frames):
            out.append(slice_for_frame(me_anna_frames[offset - 1], kind=kind, offset=offset))
        elif kind == "operator_message" and 0 < offset <= len(operator_frames):
            out.append(slice_for_frame(operator_frames[offset - 1], kind=kind, offset=offset))
        elif kind == "conversation_turn" and offset < len(grouped_turns):
            group = grouped_turns[offset]
            group_frames = [frame for frame in group.get("frames", []) if isinstance(frame, dict)]
            if speaker:
                group_frames = [frame for frame in group_frames if coerce_text(frame.get("speaker")) == speaker]
            paired = [coerce_text(frame.get("frameId")) for frame in group.get("frames", []) if isinstance(frame, dict) and coerce_text(frame.get("frameId"))]
            for frame in group_frames:
                out.append(slice_for_frame(frame, kind=kind, offset=offset, paired=paired))
    return out[:24]


def visible_transcript_slices(base_deck: dict[str, Any]) -> list[dict[str, Any]]:
    ledger = base_deck.get("visibleTranscriptLedger") if isinstance(base_deck.get("visibleTranscriptLedger"), dict) else {}
    out: list[dict[str, Any]] = []
    for frame in ledger.get("frames") if isinstance(ledger.get("frames"), list) else []:
        if not isinstance(frame, dict):
            continue
        text = coerce_text(frame.get("visibleText"))
        if not text:
            continue
        visibility = coerce_text(frame.get("visibilityClass"))
        source_ref = coerce_text(frame.get("frameId"))
        out.append(
            build_memory_evidence_slice(
                sliceId=f"mem-visible-{source_ref or uuid.uuid4().hex[:8]}",
                sourceKind="visible_transcript_frame",
                sourceRef=source_ref,
                visibleToOperator=visibility in {"visible_operator", "visible_me_anna", "leaked_internal_residue"},
                syntheticOrProbe=source_is_synthetic_or_probe(frame.get("sessionKey")),
                internalOnly=False,
                timestamp=coerce_text(frame.get("createdAt")),
                confidence=0.95,
                currentness="recent",
                excerpt=text,
                truthStatus="leaked_internal_residue" if visibility == "leaked_internal_residue" else "visible_record",
            )
        )
    return out


def historical_visible_import_slices(
    workspace: pathlib.Path,
    *,
    queries: list[dict[str, Any]] | None = None,
    limit: int = 12,
) -> list[dict[str, Any]]:
    frames = visible_ledger.read_jsonl(workspace / visible_ledger.VISIBLE_TRANSCRIPT_LEDGER_REL)
    imported = [
        visible_ledger.normalize_frame(frame)
        for frame in frames
        if isinstance(frame, dict)
        and (
            coerce_text(frame.get("sourceLane")) == "historical_visible_import"
            or coerce_text(frame.get("sourceBundleId")).startswith("historical_visible_import:")
        )
    ]
    terms = query_terms([item for item in (queries if isinstance(queries, list) else []) if isinstance(item, dict)])
    calendar_targets = query_calendar_targets([item for item in (queries if isinstance(queries, list) else []) if isinstance(item, dict)])
    if terms:
        scored_frames = [
            (
                timestamp_date_score(frame.get("createdAt"), calendar_targets)
                + sum(1 for term in terms if term in " ".join([
                    coerce_text(frame.get("visibleText")),
                    coerce_text(frame.get("sourceBundleId")),
                    coerce_text(frame.get("messageId")),
                    coerce_text(frame.get("createdAt")),
                ]).lower()),
                frame,
            )
            for frame in imported
        ]
        imported = [frame for score, frame in sorted(scored_frames, key=lambda item: (-item[0], coerce_text(item[1].get("createdAt"))), reverse=False) if score > 0]
    else:
        imported = list(reversed(imported))
    out: list[dict[str, Any]] = []
    for frame in imported[: max(1, min(50, int(limit)))]:
        text = coerce_text(frame.get("visibleText"))
        if not text:
            continue
        visibility = coerce_text(frame.get("visibilityClass"))
        source_ref = coerce_text(frame.get("frameId"))
        out.append(
            build_memory_evidence_slice(
                sliceId=f"mem-historical-visible-{source_ref or uuid.uuid4().hex[:8]}",
                sourceKind="visible_transcript_historical_import",
                sourceRef=source_ref,
                frameId=source_ref,
                turnId=coerce_text(frame.get("turnId")),
                sessionKey=coerce_text(frame.get("sessionKey")),
                speaker=coerce_text(frame.get("speaker")),
                messageId=coerce_text(frame.get("messageId")),
                channel=coerce_text(frame.get("channel")),
                visibleToOperator=visibility in {"visible_operator", "visible_me_anna", "leaked_internal_residue"},
                syntheticOrProbe=source_is_synthetic_or_probe(frame.get("sessionKey")),
                internalOnly=False,
                timestamp=coerce_text(frame.get("createdAt")),
                confidence=0.9,
                currentness="historical_import",
                excerpt=text,
                truthStatus="imported_visible_record",
            )
        )
    return out


def prior_visible_answer_historical_import_slices(workspace: pathlib.Path, base_deck: dict[str, Any]) -> list[dict[str, Any]]:
    """Carry provenance from the previous visible ME-ANNA answer's turn bundle.

    This follows structured visible-frame and turn-state references only. It does
    not infer meaning from the current prompt text.
    """

    ledger = base_deck.get("visibleTranscriptLedger") if isinstance(base_deck.get("visibleTranscriptLedger"), dict) else {}
    anchor = ledger.get("deicticAnchor") if isinstance(ledger.get("deicticAnchor"), dict) else {}
    target_frame_ids = [
        coerce_text(anchor.get("previousMeAnnaFrameId")),
        coerce_text(anchor.get("previousVisibleFrameId")),
    ]
    target_frame_ids = [item for item in target_frame_ids if item]
    if not target_frame_ids:
        return []
    frames = [item for item in (ledger.get("frames") if isinstance(ledger.get("frames"), list) else []) if isinstance(item, dict)]
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for frame_id in target_frame_ids:
        frame = next((item for item in frames if coerce_text(item.get("frameId")) == frame_id), {})
        if not frame or coerce_text(frame.get("speaker")) != "me_anna":
            continue
        turn_id = coerce_text(frame.get("turnId"))
        if not turn_id:
            continue
        state = read_json(workspace / TURN_STATE_REL / f"{turn_id}.json", {})
        shadow = (state.get("turnUnderstandingEvidence") or {}).get("mainCtlShadow") if isinstance(state.get("turnUnderstandingEvidence"), dict) else {}
        if not isinstance(shadow, dict):
            continue
        decision = shadow.get("mainCtlDecision") if isinstance(shadow.get("mainCtlDecision"), dict) else {}
        frame_binding = decision.get("frameBinding") if isinstance(decision.get("frameBinding"), dict) else {}
        source_claim_law = decision.get("sourceClaimLaw") if isinstance(decision.get("sourceClaimLaw"), dict) else {}
        deck = shadow.get("memoryEvidenceDeck") if isinstance(shadow.get("memoryEvidenceDeck"), dict) else {}
        source_slices = [
            item
            for item in (deck.get("slices") if isinstance(deck.get("slices"), list) else [])
            if isinstance(item, dict)
            and coerce_text(item.get("sourceKind")) == "visible_transcript_historical_import"
            and bool(item.get("visibleToOperator"))
            and not bool(item.get("internalOnly"))
            and coerce_text(item.get("excerpt"))
            and not coerce_text(item.get("excerpt")).startswith("[legacy_truncated_context_omitted")
        ]
        historical_binding = (
            coerce_text(frame_binding.get("bindingClass")) == "historical_visible_import"
            or bool(source_claim_law.get("historicalVisibleImport"))
            or bool(source_slices)
        )
        if not historical_binding:
            continue
        for item in source_slices:
            key = coerce_text(item.get("sliceId")) or coerce_text(item.get("sourceRef")) or coerce_text(item.get("frameId"))
            if key in seen:
                continue
            seen.add(key)
            carried = dict(item)
            carried["carriedFromVisibleFrameId"] = frame_id
            carried["carriedFromTurnId"] = turn_id
            carried["currentness"] = "prior_visible_answer_provenance"
            out.append(carried)
    return out


def promoted_fact_slices(base_deck: dict[str, Any]) -> list[dict[str, Any]]:
    state = base_deck.get("identityDoctrinePromotedFactsState") if isinstance(base_deck.get("identityDoctrinePromotedFactsState"), dict) else {}
    out: list[dict[str, Any]] = []
    for fact in state.get("facts") if isinstance(state.get("facts"), list) else []:
        if not isinstance(fact, dict):
            continue
        text = coerce_text(fact.get("summary") or fact.get("value"))
        if not text:
            continue
        source_role = coerce_text(fact.get("sourceSpeakerRole"))
        out.append(
            build_memory_evidence_slice(
                sliceId=f"mem-promoted-{coerce_text(fact.get('factId')) or uuid.uuid4().hex[:8]}",
                sourceKind="promoted_fact",
                sourceRef=coerce_text(fact.get("factId")),
                visibleToOperator=source_role == "operator",
                syntheticOrProbe=False,
                internalOnly=False,
                timestamp=coerce_text(fact.get("sourceObservedAt") or fact.get("createdAt")),
                confidence=coerce_float(fact.get("confidence"), 0.85),
                currentness="current" if coerce_text(fact.get("status")) in {"", "current"} or bool(fact.get("current", True)) else "historical",
                excerpt=text,
                truthStatus="promoted_current" if bool(fact.get("current", True)) else "promoted_historical",
            )
        )
    return out


def recent_turn_slices(base_deck: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for idx, turn in enumerate(base_deck.get("recentUserTurns") if isinstance(base_deck.get("recentUserTurns"), list) else [], 1):
        if not isinstance(turn, dict):
            continue
        text = coerce_text(turn.get("promptPreview"))
        if text:
            out.append(
                build_memory_evidence_slice(
                    sliceId=f"mem-recent-user-{coerce_text(turn.get('turnId')) or idx}",
                    sourceKind="recent_turn_bundle",
                    sourceRef=coerce_text(turn.get("turnId")),
                    visibleToOperator=True,
                    syntheticOrProbe=source_is_synthetic_or_probe(base_deck.get("threadId")),
                    internalOnly=False,
                    timestamp="",
                    confidence=0.65,
                    currentness="recent",
                    excerpt=text,
                    truthStatus="recent_operator_turn",
                )
            )
    for idx, turn in enumerate(base_deck.get("recentAssistantTurns") if isinstance(base_deck.get("recentAssistantTurns"), list) else [], 1):
        if not isinstance(turn, dict):
            continue
        text = coerce_text(turn.get("assistantText"))
        if text:
            out.append(
                build_memory_evidence_slice(
                    sliceId=f"mem-recent-assistant-{coerce_text(turn.get('turnId')) or idx}",
                    sourceKind="recent_turn_bundle",
                    sourceRef=coerce_text(turn.get("turnId")),
                    visibleToOperator=True,
                    syntheticOrProbe=source_is_synthetic_or_probe(base_deck.get("threadId")),
                    internalOnly=False,
                    timestamp="",
                    confidence=0.6,
                    currentness="recent",
                    excerpt=text,
                    truthStatus="recent_me_anna_turn",
                )
            )
    return out


def continuity_frontier_slices(workspace: pathlib.Path) -> list[dict[str, Any]]:
    text = coerce_text(read_text(workspace / CONTINUITY_FRONTIER_REL, 5000))
    if not text:
        return []
    return [
        build_memory_evidence_slice(
            sliceId="mem-continuity-frontier",
            sourceKind="continuity_frontier",
            sourceRef=str(CONTINUITY_FRONTIER_REL).replace("\\", "/"),
            visibleToOperator=False,
            syntheticOrProbe=False,
            internalOnly=False,
            timestamp="",
            confidence=0.55,
            currentness="latest_file_tail",
            excerpt=text,
            truthStatus="continuity_support",
        )
    ]


def operator_message_slices(workspace: pathlib.Path, limit: int = 12) -> list[dict[str, Any]]:
    db_path = workspace / DB_REL
    if not db_path.exists():
        return []
    try:
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        table = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='operator_messages';"
        ).fetchone()
        if not table:
            conn.close()
            return []
        columns = {str(row["name"]) for row in conn.execute("PRAGMA table_info(operator_messages);").fetchall()}
        text_column = next((name for name in ("visible_text", "message", "text", "body", "content") if name in columns), "")
        if not text_column:
            conn.close()
            return []
        visibility_column = next((name for name in ("visibility_class", "visibilityClass", "visibility") if name in columns), "")
        if not visibility_column:
            conn.close()
            return []
        timestamp_column = next((name for name in ("created_at", "createdAt", "timestamp") if name in columns), "")
        id_column = next((name for name in ("message_id", "messageId", "id") if name in columns), "")
        order = timestamp_column or id_column or "rowid"
        rows = conn.execute(f"SELECT * FROM operator_messages ORDER BY {order} DESC LIMIT ?", (max(1, min(50, int(limit))),)).fetchall()
        conn.close()
    except Exception:
        return []
    out: list[dict[str, Any]] = []
    for idx, row in enumerate(rows, 1):
        text = coerce_text(row[text_column])
        if not text:
            continue
        visibility = coerce_text(row[visibility_column])
        if not visibility:
            continue
        visible = visibility in {"operator_visible", "visible_operator", "visible_me_anna", "sent", "delivered"}
        out.append(
            build_memory_evidence_slice(
                sliceId=f"mem-operator-message-{coerce_text(row[id_column]) if id_column else idx}",
                sourceKind="operator_message_record",
                sourceRef=coerce_text(row[id_column]) if id_column else f"operator_messages:{idx}",
                visibleToOperator=visible,
                syntheticOrProbe=False,
                internalOnly=not visible,
                timestamp=coerce_text(row[timestamp_column]) if timestamp_column else "",
                confidence=0.7 if visible else 0.45,
                currentness="recent",
                excerpt=text,
                truthStatus="operator_message_visible" if visible else "operator_message_not_visible",
            )
        )
    return out


def query_terms(queries: list[dict[str, Any]]) -> set[str]:
    terms: set[str] = set()
    for query in queries:
        if not isinstance(query, dict):
            continue
        merged = " ".join(coerce_text(query.get(key)) for key in ("query", "semanticQuery", "intent", "whyNeeded"))
        for part in merged.lower().replace("_", " ").split():
            cleaned = "".join(ch for ch in part if ch.isalnum())
            if len(cleaned) > 2 and cleaned not in QUERY_TERM_STOPWORDS:
                terms.add(cleaned)
    return terms


def score_slice(memory_slice: dict[str, Any], terms: set[str]) -> int:
    if not terms:
        return 1
    text = " ".join(
        coerce_text(memory_slice.get(key))
        for key in ("sourceKind", "sourceRef", "excerpt", "truthStatus")
    ).lower()
    return sum(1 for term in terms if term in text)


def retrieve_memory_evidence(
    workspace: pathlib.Path,
    base_deck: dict[str, Any],
    *,
    selected_queries: list[dict[str, Any]] | None = None,
    limit: int = 16,
) -> dict[str, Any]:
    queries = [item for item in (selected_queries if isinstance(selected_queries, list) else []) if isinstance(item, dict)]
    allowed_sources = query_allowed_sources(queries)
    exact_offset_slices = (
        exact_visible_transcript_offset_slices(workspace, base_deck, queries)
        if source_scope_allows(allowed_sources, "visible_transcript_exact_offset")
        else []
    )
    prior_visible_answer_slices = (
        prior_visible_answer_historical_import_slices(workspace, base_deck)
        if source_scope_allows(allowed_sources, "visible_transcript_historical_import")
        else []
    )
    slices: list[dict[str, Any]] = []
    if source_scope_allows(allowed_sources, "visible_transcript_exact_offset"):
        slices.extend(exact_offset_slices)
    if source_scope_allows(allowed_sources, "visible_transcript_historical_import"):
        slices.extend(prior_visible_answer_slices)
        slices.extend(historical_visible_import_slices(workspace, queries=queries, limit=24))
    if source_scope_allows(allowed_sources, "visible_transcript_recent"):
        slices.extend(visible_transcript_slices(base_deck))
    if source_scope_allows(allowed_sources, "promoted_memory_facts"):
        slices.extend(promoted_fact_slices(base_deck))
    if source_scope_allows(allowed_sources, "recent_turn_bundle"):
        slices.extend(recent_turn_slices(base_deck))
    if source_scope_allows(allowed_sources, "continuity_frontier"):
        slices.extend(continuity_frontier_slices(workspace))
    if source_scope_allows(allowed_sources, "operator_messages_explicit_visibility"):
        slices.extend(operator_message_slices(workspace, limit=8))
    terms = query_terms(queries)
    calendar_targets = query_calendar_targets(queries)
    scored = [(score_slice(item, terms) + timestamp_date_score(item.get("timestamp"), calendar_targets), item) for item in slices]
    scored.sort(
        key=lambda item: (
            -item[0],
            0 if item[1].get("visibleToOperator") else 1,
            0 if not item[1].get("internalOnly") else 1,
            item[1].get("sourceKind") or "",
            item[1].get("sourceRef") or "",
        )
    )
    selected = [item for score, item in scored if score > 0] if terms else [item for _, item in scored]
    exact_ids = {coerce_text(item.get("sliceId")) for item in exact_offset_slices if coerce_text(item.get("sliceId"))}
    if exact_ids:
        selected = [
            *[item for item in exact_offset_slices if coerce_text(item.get("sliceId")) in exact_ids],
            *[item for item in selected if coerce_text(item.get("sliceId")) not in exact_ids],
        ]
    prior_ids = {coerce_text(item.get("sliceId")) for item in prior_visible_answer_slices if coerce_text(item.get("sliceId"))}
    if prior_ids:
        selected = [
            *[item for item in prior_visible_answer_slices if coerce_text(item.get("sliceId")) in prior_ids],
            *[item for item in selected if coerce_text(item.get("sliceId")) not in prior_ids],
        ]
    selected = selected[: max(1, min(50, int(limit)))]
    return {
        "available": True,
        "kind": "me_anna_memory_evidence_deck_v1",
        "retrievalMode": "provenance_bound_no_bulk_import",
        "queryCount": len(queries),
        "sliceCount": len(selected),
        "slices": selected,
        "summary": " / ".join(
            f"{coerce_text(item.get('sourceKind'))}:{coerce_text(item.get('sourceRef'))}"
            for item in selected[:3]
            if coerce_text(item.get("sourceKind")) or coerce_text(item.get("sourceRef"))
        ),
        "summaryPreview": normalize_preview(" / ".join(item.get("excerpt", "") for item in selected[:3]), 600),
        "createdAt": now_iso(),
    }
