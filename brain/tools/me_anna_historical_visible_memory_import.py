#!/usr/bin/env python3
"""Audit and import provenance-bound historical visible transcript records."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
from datetime import datetime, timezone
from typing import Any

import me_anna_visible_transcript_ledger as visible_ledger


REPORT_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "historical-visible-memory-import-report.json"
TURN_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "turn-state"
DEBUG_CONTEXT_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "debug-context"
BACKVOICE_REQUEST_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "backvoice-requests-terminal"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def read_json(path: pathlib.Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def stable_id(*parts: Any, prefix: str = "hist") -> str:
    text = "\n".join(coerce_text(part) for part in parts)
    return f"{prefix}-{hashlib.sha1(text.encode('utf-8', errors='ignore')).hexdigest()[:16]}"


def parse_telegram_timestamp(value: Any) -> str:
    raw = coerce_text(value)
    if not raw:
        return ""
    normalized = re.sub(r"\bGMT([+-])(\d{1,2})\b", lambda m: f"{m.group(1)}{int(m.group(2)):02d}00", raw)
    for fmt in ("%a %Y-%m-%d %H:%M %z", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S%z"):
        try:
            dt = datetime.strptime(normalized, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        except Exception:
            continue
    return raw


def parse_iso_utc(value: Any) -> datetime | None:
    raw = coerce_text(value)
    if not raw:
        return None
    try:
        normalized = raw.replace("Z", "+00:00")
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def extract_conversation_metadata(prompt: Any) -> dict[str, str]:
    text = coerce_text(prompt)
    if not text:
        return {}
    match = re.search(r"Conversation info \(untrusted metadata\):\s*```json\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if not match:
        return {}
    try:
        payload = json.loads(match.group(1))
    except Exception:
        return {}
    if not isinstance(payload, dict):
        return {}
    return {
        "messageId": coerce_text(payload.get("message_id")),
        "senderId": coerce_text(payload.get("sender_id")),
        "sender": coerce_text(payload.get("sender")),
        "telegramTimestampRaw": coerce_text(payload.get("timestamp")),
        "telegramTimestamp": parse_telegram_timestamp(payload.get("timestamp")),
    }


def prompt_body_after_metadata(prompt: Any) -> str:
    text = coerce_text(prompt)
    if not text:
        return ""
    ends = [match.end() for match in re.finditer(r"```", text)]
    if len(ends) >= 4:
        return text[ends[3] :].strip()
    return text


def metadata_index_from_backvoice_requests(workspace: pathlib.Path) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    root = workspace / BACKVOICE_REQUEST_REL
    for path in sorted(root.glob("*.json")) if root.exists() else []:
        payload = read_json(path)
        if not isinstance(payload, dict):
            continue
        turn_id = coerce_text(payload.get("turnId"))
        metadata = extract_conversation_metadata(payload.get("prompt"))
        if turn_id and metadata:
            metadata["metadataSourcePath"] = str(path)
            out[turn_id] = metadata
    return out


def candidate_from_controller_input(
    *,
    workspace: pathlib.Path,
    path: pathlib.Path,
    payload: dict[str, Any],
    source_kind: str,
    metadata_by_turn: dict[str, dict[str, str]],
) -> dict[str, Any]:
    directive = payload.get("codexTemporalDirective") if isinstance(payload.get("codexTemporalDirective"), dict) else {}
    input_payload = directive.get("input") if isinstance(directive.get("input"), dict) else {}
    text = coerce_text(input_payload.get("raw_utterance"))
    turn_id = coerce_text(payload.get("turnId") or input_payload.get("turn_id"))
    session_key = coerce_text(payload.get("sessionKey") or input_payload.get("session_key"))
    source_surface = coerce_text(input_payload.get("source_surface"))
    metadata = metadata_by_turn.get(turn_id, {})
    message_id = coerce_text(input_payload.get("message_id")) or coerce_text(metadata.get("messageId"))
    timestamp = coerce_text(input_payload.get("timestamp")) or coerce_text(metadata.get("telegramTimestamp")) or coerce_text(payload.get("createdAt"))
    channel = visible_ledger.resolve_visible_channel(session_key=session_key, source_surface=source_surface or "telegram")
    visible_proof = bool(text and session_key and (channel == "telegram" or source_surface == "telegram"))
    rel_path = str(path.relative_to(workspace)) if path.is_relative_to(workspace) else str(path)
    visibility_class = "visible_operator" if visible_proof else "unknown_visibility"
    candidate_class = "operator_visible" if visible_proof else "unknown_visibility"
    unsafe_reason = "" if visible_proof else "missing_explicit_visible_telegram_source"
    return {
        "kind": "historical_visible_memory_candidate_v1",
        "candidateId": stable_id(turn_id, message_id, text, rel_path, prefix="hist-visible"),
        "candidateClass": candidate_class,
        "speaker": "operator",
        "visibilityClass": visibility_class,
        "importSafe": visible_proof,
        "unsafeReason": unsafe_reason,
        "turnId": turn_id,
        "sessionKey": session_key,
        "messageId": message_id,
        "channel": channel,
        "timestamp": timestamp,
        "telegramTimestampRaw": coerce_text(metadata.get("telegramTimestampRaw")),
        "senderId": coerce_text(metadata.get("senderId")),
        "sender": coerce_text(metadata.get("sender")),
        "text": text,
        "sourceKind": source_kind,
        "sourcePath": rel_path,
        "sourceField": "codexTemporalDirective.input.raw_utterance",
        "metadataSourcePath": coerce_text(metadata.get("metadataSourcePath")),
    }


def candidate_from_backvoice_request(workspace: pathlib.Path, path: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    prompt = coerce_text(payload.get("prompt"))
    metadata = extract_conversation_metadata(prompt)
    rel_path = str(path.relative_to(workspace)) if path.is_relative_to(workspace) else str(path)
    text = prompt_body_after_metadata(prompt)
    return {
        "kind": "historical_visible_memory_candidate_v1",
        "candidateId": stable_id(payload.get("turnId"), payload.get("requestId"), rel_path, prefix="hist-backvoice"),
        "candidateClass": "backvoice_advisory",
        "speaker": "operator",
        "visibilityClass": "unsafe_to_import",
        "importSafe": False,
        "unsafeReason": "backvoice_request_is_internal_advisory_copy_not_delivery_proof",
        "turnId": coerce_text(payload.get("turnId")),
        "sessionKey": coerce_text(payload.get("sessionKey")),
        "messageId": coerce_text(metadata.get("messageId")),
        "channel": visible_ledger.resolve_visible_channel(session_key=payload.get("sessionKey"), source_surface="telegram"),
        "timestamp": coerce_text(metadata.get("telegramTimestamp")) or coerce_text(payload.get("createdAt")),
        "telegramTimestampRaw": coerce_text(metadata.get("telegramTimestampRaw")),
        "senderId": coerce_text(metadata.get("senderId")),
        "sender": coerce_text(metadata.get("sender")),
        "text": text,
        "sourceKind": "backvoice_advisory",
        "sourcePath": rel_path,
        "sourceField": "prompt",
        "metadataSourcePath": rel_path,
    }


def candidate_from_visible_ledger_frame(workspace: pathlib.Path, frame: dict[str, Any]) -> dict[str, Any]:
    """Represent existing visible-ledger records in the audit without re-importing them."""

    normalized = visible_ledger.normalize_frame(frame)
    speaker = coerce_text(normalized.get("speaker"))
    visibility = coerce_text(normalized.get("visibilityClass"))
    candidate_class = (
        "operator_visible"
        if speaker == "operator" and visibility == "visible_operator"
        else "me_anna_visible"
        if speaker == "me_anna" and visibility == "visible_me_anna"
        else "unsafe_to_import"
    )
    return {
        "kind": "historical_visible_memory_candidate_v1",
        "candidateId": coerce_text(normalized.get("frameId")) or stable_id(normalized.get("turnId"), normalized.get("messageId"), normalized.get("visibleText"), prefix="hist-ledger"),
        "candidateClass": candidate_class,
        "speaker": speaker,
        "visibilityClass": visibility,
        "importSafe": False,
        "unsafeReason": "already_visible_ledger_record_not_import_candidate" if candidate_class in {"operator_visible", "me_anna_visible"} else "ledger_frame_not_normal_visible",
        "turnId": coerce_text(normalized.get("turnId")),
        "sessionKey": coerce_text(normalized.get("sessionKey")),
        "messageId": coerce_text(normalized.get("messageId")),
        "channel": coerce_text(normalized.get("channel")),
        "timestamp": coerce_text(normalized.get("createdAt")),
        "telegramTimestampRaw": "",
        "senderId": "",
        "sender": "",
        "text": coerce_text(normalized.get("visibleText")),
        "sourceKind": "visible_transcript_ledger",
        "sourcePath": str(visible_ledger.VISIBLE_TRANSCRIPT_LEDGER_REL),
        "sourceField": "visibleText",
        "metadataSourcePath": str(visible_ledger.VISIBLE_TRANSCRIPT_LEDGER_REL),
    }


def dedupe_candidates(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str, str]] = set()
    for item in candidates:
        source_key = "visible_proof" if coerce_text(item.get("candidateClass")) in {"operator_visible", "me_anna_visible"} else coerce_text(item.get("sourceKind"))
        key = (
            coerce_text(item.get("candidateClass")),
            source_key,
            coerce_text(item.get("speaker")),
            coerce_text(item.get("turnId")),
            coerce_text(item.get("messageId")),
            hashlib.sha1(coerce_text(item.get("text")).encode("utf-8", errors="ignore")).hexdigest(),
        )
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def audit_historical_visible_memory(workspace: pathlib.Path) -> dict[str, Any]:
    metadata_by_turn = metadata_index_from_backvoice_requests(workspace)
    candidates: list[dict[str, Any]] = []
    for rel, source_kind in ((TURN_STATE_REL, "legacy_turn_state"), (DEBUG_CONTEXT_REL, "legacy_debug_context")):
        root = workspace / rel
        for path in sorted(root.glob("*.json")) if root.exists() else []:
            payload = read_json(path)
            if not isinstance(payload, dict):
                continue
            candidate = candidate_from_controller_input(
                workspace=workspace,
                path=path,
                payload=payload,
                source_kind=source_kind,
                metadata_by_turn=metadata_by_turn,
            )
            if coerce_text(candidate.get("text")):
                candidates.append(candidate)
    backvoice_root = workspace / BACKVOICE_REQUEST_REL
    for path in sorted(backvoice_root.glob("*.json")) if backvoice_root.exists() else []:
        payload = read_json(path)
        if isinstance(payload, dict) and coerce_text(payload.get("prompt")):
            candidates.append(candidate_from_backvoice_request(workspace, path, payload))
    for frame in visible_ledger.read_jsonl(workspace / visible_ledger.VISIBLE_TRANSCRIPT_LEDGER_REL):
        if isinstance(frame, dict) and coerce_text(frame.get("visibleText")):
            candidates.append(candidate_from_visible_ledger_frame(workspace, frame))
    candidates = dedupe_candidates(candidates)
    april_candidates = [
        item for item in candidates
        if coerce_text(item.get("messageId")) == "2589"
        or "i am the one that named you" in coerce_text(item.get("text")).lower()
    ]
    april_operator = [item for item in april_candidates if coerce_text(item.get("candidateClass")) == "operator_visible"]
    april_session_keys = {coerce_text(item.get("sessionKey")) for item in april_operator if coerce_text(item.get("sessionKey"))}
    april_operator_times = [parse_iso_utc(item.get("timestamp")) for item in april_operator]
    april_operator_times = [item for item in april_operator_times if item is not None]
    paired_window_candidates: list[dict[str, Any]] = []
    for item in candidates:
        if coerce_text(item.get("speaker")) != "me_anna":
            continue
        if coerce_text(item.get("candidateClass")) != "me_anna_visible":
            continue
        if april_session_keys and coerce_text(item.get("sessionKey")) not in april_session_keys:
            continue
        item_time = parse_iso_utc(item.get("timestamp"))
        if item_time is None or not april_operator_times:
            continue
        if any(0 <= (item_time - operator_time).total_seconds() <= 45 * 60 for operator_time in april_operator_times):
            paired = dict(item)
            paired["pairingReason"] = "same_session_after_april10_operator_message_within_45_minutes"
            paired_window_candidates.append(paired)
    april_me_anna: list[dict[str, Any]] = []
    for paired in paired_window_candidates:
        if coerce_text(paired.get("candidateId")) not in {coerce_text(item.get("candidateId")) for item in april_me_anna}:
            april_me_anna.append(paired)
    counts: dict[str, int] = {}
    for item in candidates:
        key = coerce_text(item.get("candidateClass")) or "unknown"
        counts[key] = counts.get(key, 0) + 1
    report = {
        "kind": "historical_visible_memory_import_report_v1",
        "available": True,
        "generatedAt": now_iso(),
        "candidateCount": len(candidates),
        "countsByCandidateClass": counts,
        "importSafeCount": sum(1 for item in candidates if bool(item.get("importSafe"))),
        "april10Exchange": {
            "operatorMessageFound": bool(april_operator),
            "operatorMessages": april_operator,
            "pairedMeAnnaAnswerFound": bool(april_me_anna),
            "pairedMeAnnaAnswers": april_me_anna,
            "unsafeOrAdvisoryCandidates": [
                item for item in april_candidates
                if not bool(item.get("importSafe"))
            ],
        },
        "candidates": candidates,
        "reportPath": str(REPORT_REL),
    }
    write_json(workspace / REPORT_REL, report)
    return report


def existing_import_keys(workspace: pathlib.Path) -> set[tuple[str, str, str, str]]:
    keys: set[tuple[str, str, str, str]] = set()
    for frame in visible_ledger.read_jsonl(workspace / visible_ledger.VISIBLE_TRANSCRIPT_LEDGER_REL):
        keys.add(
            (
                coerce_text(frame.get("speaker")),
                coerce_text(frame.get("turnId")),
                coerce_text(frame.get("messageId")),
                coerce_text(frame.get("sourceBundleId")),
            )
        )
    return keys


def import_safe_candidates(workspace: pathlib.Path, candidates: list[dict[str, Any]]) -> dict[str, Any]:
    keys = existing_import_keys(workspace)
    imported: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    for candidate in candidates:
        if not bool(candidate.get("importSafe")):
            skipped.append({"candidateId": coerce_text(candidate.get("candidateId")), "reason": coerce_text(candidate.get("unsafeReason")) or "not_import_safe"})
            continue
        source_bundle_id = f"historical_visible_import:{coerce_text(candidate.get('sourcePath'))}:{coerce_text(candidate.get('sourceField'))}"
        key = (
            coerce_text(candidate.get("speaker")),
            coerce_text(candidate.get("turnId")),
            coerce_text(candidate.get("messageId")),
            source_bundle_id,
        )
        if key in keys:
            skipped.append({"candidateId": coerce_text(candidate.get("candidateId")), "reason": "already_imported"})
            continue
        frame = visible_ledger.record_visible_frame(
            workspace,
            {
                "frameId": coerce_text(candidate.get("candidateId")),
                "turnId": coerce_text(candidate.get("turnId")),
                "sessionKey": coerce_text(candidate.get("sessionKey")),
                "messageId": coerce_text(candidate.get("messageId")),
                "channel": coerce_text(candidate.get("channel")) or "telegram",
                "speaker": coerce_text(candidate.get("speaker")),
                "visibleText": coerce_text(candidate.get("text")),
                "visibilityClass": coerce_text(candidate.get("visibilityClass")) or "visible_operator",
                "internalResidueClass": "none",
                "sourceLane": "historical_visible_import",
                "sourceRole": "operator" if coerce_text(candidate.get("speaker")) == "operator" else "main_visible",
                "answerFrameKind": "operator_message" if coerce_text(candidate.get("speaker")) == "operator" else "answer",
                "sourceBundleId": source_bundle_id,
                "createdAt": coerce_text(candidate.get("timestamp")) or now_iso(),
            },
        )
        if frame:
            imported.append(frame)
            keys.add(key)
    return {
        "kind": "historical_visible_memory_import_result_v1",
        "available": True,
        "importedCount": len(imported),
        "skippedCount": len(skipped),
        "importedFrames": imported,
        "skipped": skipped[:100],
        "createdAt": now_iso(),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", default=".")
    parser.add_argument("--import-safe", action="store_true")
    args = parser.parse_args(argv)
    workspace = pathlib.Path(args.workspace).resolve()
    report = audit_historical_visible_memory(workspace)
    result: dict[str, Any] = {}
    if args.import_safe:
        candidates = report.get("candidates") if isinstance(report.get("candidates"), list) else []
        result = import_safe_candidates(workspace, [item for item in candidates if isinstance(item, dict)])
    print(json.dumps({"report": report, "importResult": result}, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
