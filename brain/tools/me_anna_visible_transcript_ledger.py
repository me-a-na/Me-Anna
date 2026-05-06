#!/usr/bin/env python3
"""Delivery-grounded visible transcript ledger for ME-ANNA."""

from __future__ import annotations

import json
import pathlib
import uuid
from datetime import datetime, timezone
from typing import Any


VISIBLE_TRANSCRIPT_LEDGER_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "visible-transcript-ledger.jsonl"
VISIBLE_TRANSCRIPT_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "visible-transcript-state.json"

VISIBLE_CLASSES = {"visible_operator", "visible_me_anna", "leaked_internal_residue"}
INTERNAL_RESIDUE_CLASSES = {"none", "leaked_11d", "leaked_fail_closed", "leaked_debug", "leaked_review_notice"}
VISIBLE_CHANNELS = {"telegram", "proof_harness", "browser", "web", "local", "cli", "other"}
RETRACTED_FRAME_STATUSES = {"retracted", "superseded", "proof_artifact_retracted", "invalidated"}
DEFERRED_DUE_PROTOCOL_ENVELOPE_MARKER = "Due-time execution context:"
DEFERRED_DUE_PROTOCOL_ENVELOPE_RETRACTION_REASON = "deferred_due_task_protocol_envelope_was_not_operator_visible_text"
OPENCLAW_PROOF_CONTEXT_HEADER = "Controller context:"
OPENCLAW_PROOF_CONTEXT_RETRACTION_REASON = "openclaw_main_proof_context_header_was_not_operator_visible_text"

MACHINERY_DIAGNOSTICS = (
    "Main/CTL structured semantic ownership is unavailable",
    "Main/CTL family authority is incomplete",
    "shadow_contract_only",
    "legacy_fallback",
)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return int(default)


def normalize_preview(value: Any, max_chars: int = 320) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def schema_placeholder_artifact(text: Any) -> bool:
    stripped = coerce_text(text)
    if not stripped:
        return False
    lowered = stripped.lower()
    if stripped.startswith('{"answer"') or stripped.startswith("{'answer'"):
        if "<escaped inner json object" in lowered or "matching the required schema" in lowered:
            return True
        try:
            parsed = json.loads(stripped)
        except Exception:
            parsed = {}
        if isinstance(parsed, dict) and set(parsed.keys()) == {"answer"}:
            answer = coerce_text(parsed.get("answer")).lower()
            if "<escaped inner json object" in answer or "matching the required schema" in answer:
                return True
    return False


def resolve_visible_channel(*, session_key: Any = "", source_surface: Any = "", fallback: Any = "") -> str:
    """Resolve the actual operator-visible delivery surface.

    `originClass` values such as `operator` or `main` are authority/role
    metadata, not delivery channels. This resolver is intentionally metadata
    based and does not infer semantic meaning from prompt text.
    """

    candidates = [source_surface, fallback]
    for raw in candidates:
        candidate = coerce_text(raw).lower()
        if not candidate:
            continue
        if candidate in {"operator", "operator_visible", "main", "main_visible", "system", "internal"}:
            continue
        if "telegram" in candidate:
            return "telegram"
        if "proof_harness" in candidate or "proof-harness" in candidate:
            return "proof_harness"
        if "browser" in candidate:
            return "browser"
        if candidate in {"web", "local", "cli"}:
            return candidate
        if candidate in VISIBLE_CHANNELS:
            return candidate
    session_lower = coerce_text(session_key).lower()
    if "telegram" in session_lower:
        return "telegram"
    if "proof_harness" in session_lower or "proof-harness" in session_lower:
        return "proof_harness"
    if "browser" in session_lower:
        return "browser"
    return "other"


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def read_jsonl(path: pathlib.Path, *, limit: int = 0) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            try:
                parsed = json.loads(line)
            except Exception:
                continue
            if isinstance(parsed, dict):
                rows.append(parsed)
    if limit > 0:
        return rows[-limit:]
    return rows


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True, sort_keys=True) + "\n")


def classify_internal_residue(text: Any, *, source_lane: Any = "", source_role: Any = "", visibility_class: Any = "") -> str:
    normalized = coerce_text(text)
    lowered = normalized.lower()
    lane = coerce_text(source_lane).lower()
    role = coerce_text(source_role).lower()
    visibility = coerce_text(visibility_class).lower()
    if not normalized:
        return "none"
    if schema_placeholder_artifact(normalized):
        return "leaked_debug"
    if any(marker in normalized for marker in MACHINERY_DIAGNOSTICS):
        return "leaked_fail_closed"
    if "promote this" in lowered or "review candidate" in lowered or "review-candidate" in lowered:
        return "leaked_review_notice"
    if lane in {"11d", "learning_11d"} or "11d" in role:
        return "leaked_11d"
    if visibility == "internal_only" or role in {"internal_residue", "debug"}:
        return "leaked_debug"
    return "none"


def normalize_frame(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    text = coerce_text(payload.get("visibleText") or payload.get("text") or payload.get("message"))
    truth_status = coerce_text(payload.get("truthStatus") or payload.get("status")) or "current"
    residue = coerce_text(payload.get("internalResidueClass"))
    if residue not in INTERNAL_RESIDUE_CLASSES:
        residue = classify_internal_residue(
            text,
            source_lane=payload.get("sourceLane"),
            source_role=payload.get("sourceRole"),
            visibility_class=payload.get("visibilityClass"),
        )
    visibility = coerce_text(payload.get("visibilityClass"))
    if visibility not in VISIBLE_CLASSES:
        if residue != "none":
            visibility = "leaked_internal_residue"
        else:
            speaker = coerce_text(payload.get("speaker"))
            visibility = "visible_operator" if speaker == "operator" else "visible_me_anna"
    speaker = coerce_text(payload.get("speaker"))
    if speaker not in {"operator", "me_anna"}:
        speaker = "operator" if visibility == "visible_operator" else "me_anna"
    return {
        "frameId": coerce_text(payload.get("frameId")) or f"vf-{uuid.uuid4().hex[:16]}",
        "turnId": coerce_text(payload.get("turnId")),
        "sessionKey": coerce_text(payload.get("sessionKey")),
        "messageId": coerce_text(payload.get("messageId")),
        "deliveryMessageId": coerce_text(payload.get("deliveryMessageId")) or coerce_text(payload.get("telegramMessageId")),
        "deliveryReceiptAt": coerce_text(payload.get("deliveryReceiptAt")),
        "sourceMessageId": coerce_text(payload.get("sourceMessageId")),
        "channel": resolve_visible_channel(
            session_key=payload.get("sessionKey"),
            source_surface=payload.get("channel"),
            fallback=payload.get("sourceSurface"),
        ),
        "speaker": speaker,
        "visibleText": text,
        "visibleTextPreview": normalize_preview(text, 500),
        "visibilityClass": visibility,
        "internalResidueClass": residue,
        "sourceLane": coerce_text(payload.get("sourceLane")) or ("operator" if speaker == "operator" else "main"),
        "sourceRole": coerce_text(payload.get("sourceRole")) or ("operator" if speaker == "operator" else "main_visible"),
        "answerFrameKind": coerce_text(payload.get("answerFrameKind")) or ("operator_message" if speaker == "operator" else "answer"),
        "truthStatus": truth_status,
        "provenanceClass": coerce_text(payload.get("provenanceClass")),
        "supersededBy": coerce_text(payload.get("supersededBy") or payload.get("supersededByFrameId")),
        "retractionReason": coerce_text(payload.get("retractionReason")),
        "sourceBundleId": coerce_text(payload.get("sourceBundleId")),
        "referentRefs": [coerce_text(item) for item in (payload.get("referentRefs") if isinstance(payload.get("referentRefs"), list) else []) if coerce_text(item)][:12],
        "supersedesFrameId": coerce_text(payload.get("supersedesFrameId")),
        "createdAt": coerce_text(payload.get("createdAt")) or now_iso(),
    }


def frame_is_retracted(frame: dict[str, Any] | None) -> bool:
    item = frame if isinstance(frame, dict) else {}
    status = coerce_text(item.get("truthStatus") or item.get("status")).lower()
    return status in RETRACTED_FRAME_STATUSES or bool(coerce_text(item.get("retractionReason")))


def frame_is_deferred_due_protocol_envelope_artifact(frame: dict[str, Any] | None) -> bool:
    """Identify internal due-task protocol envelopes that were misfiled as operator text.

    This is a protocol-envelope artifact check, not a semantic classifier. It is
    intentionally bound to the exact controller envelope marker plus due-packet
    operator-frame metadata.
    """

    item = normalize_frame(frame if isinstance(frame, dict) else {})
    text = coerce_text(item.get("visibleText"))
    message_id = coerce_text(item.get("messageId"))
    return bool(
        text.startswith(DEFERRED_DUE_PROTOCOL_ENVELOPE_MARKER)
        and coerce_text(item.get("speaker")) == "operator"
        and coerce_text(item.get("answerFrameKind")) == "operator_message"
        and message_id.startswith("dpt-")
    )


def frame_is_openclaw_proof_context_header_artifact(frame: dict[str, Any] | None) -> bool:
    """Identify the exact internal OpenClaw proof prompt header if it leaked.

    This is a transport/proof-artifact check. It requires the exact header text,
    no delivery receipt, and the default side-effecting OpenClaw main session.
    """

    item = normalize_frame(frame if isinstance(frame, dict) else {})
    return bool(
        coerce_text(item.get("visibleText")) == OPENCLAW_PROOF_CONTEXT_HEADER
        and coerce_text(item.get("speaker")) == "operator"
        and coerce_text(item.get("answerFrameKind")) == "operator_message"
        and coerce_text(item.get("sessionKey")) == "agent:main:main"
        and coerce_text(item.get("channel")) == "other"
        and not coerce_text(item.get("deliveryMessageId"))
    )


def quarantine_deferred_due_protocol_envelope_frames(
    workspace: pathlib.Path,
    *,
    reason: str = DEFERRED_DUE_PROTOCOL_ENVELOPE_RETRACTION_REASON,
) -> dict[str, Any]:
    ledger_path = workspace / VISIBLE_TRANSCRIPT_LEDGER_REL
    frames = read_jsonl(ledger_path)
    updated_frames: list[dict[str, Any]] = []
    quarantined: list[dict[str, Any]] = []
    for raw in frames:
        if not isinstance(raw, dict):
            continue
        frame = normalize_frame(raw)
        if frame_is_deferred_due_protocol_envelope_artifact(frame) and not frame_is_retracted(frame):
            frame["truthStatus"] = "proof_artifact_retracted"
            frame["provenanceClass"] = "failed_live_proof_artifact"
            frame["retractionReason"] = coerce_text(reason) or DEFERRED_DUE_PROTOCOL_ENVELOPE_RETRACTION_REASON
            quarantined.append(
                {
                    "frameId": coerce_text(frame.get("frameId")),
                    "turnId": coerce_text(frame.get("turnId")),
                    "sessionKey": coerce_text(frame.get("sessionKey")),
                    "messageId": coerce_text(frame.get("messageId")),
                    "createdAt": coerce_text(frame.get("createdAt")),
                }
            )
        updated_frames.append(frame)
    if frames and quarantined:
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger_path.write_text(
            "".join(json.dumps(item, ensure_ascii=True, sort_keys=True) + "\n" for item in updated_frames),
            encoding="utf-8",
        )
    state = refresh_visible_transcript_state(workspace, updated_frames)
    return {
        "status": "PASS",
        "quarantinedCount": len(quarantined),
        "quarantinedFrames": quarantined,
        "state": state,
        "ledgerPath": str(VISIBLE_TRANSCRIPT_LEDGER_REL),
        "statePath": str(VISIBLE_TRANSCRIPT_STATE_REL),
    }


def quarantine_openclaw_proof_context_frames(
    workspace: pathlib.Path,
    *,
    reason: str = OPENCLAW_PROOF_CONTEXT_RETRACTION_REASON,
) -> dict[str, Any]:
    ledger_path = workspace / VISIBLE_TRANSCRIPT_LEDGER_REL
    frames = read_jsonl(ledger_path)
    normalized_frames = [normalize_frame(item) for item in frames if isinstance(item, dict)]
    artifact_turn_ids = {
        coerce_text(frame.get("turnId"))
        for frame in normalized_frames
        if frame_is_openclaw_proof_context_header_artifact(frame) and not frame_is_retracted(frame)
    }
    artifact_turn_ids.discard("")
    quarantined: list[dict[str, Any]] = []
    updated_frames: list[dict[str, Any]] = []
    for frame in normalized_frames:
        same_artifact_turn = (
            coerce_text(frame.get("turnId")) in artifact_turn_ids
            and coerce_text(frame.get("sessionKey")) == "agent:main:main"
            and coerce_text(frame.get("channel")) == "other"
            and not coerce_text(frame.get("deliveryMessageId"))
        )
        if same_artifact_turn and not frame_is_retracted(frame):
            frame["truthStatus"] = "proof_artifact_retracted"
            frame["provenanceClass"] = "failed_live_proof_artifact"
            frame["retractionReason"] = coerce_text(reason) or OPENCLAW_PROOF_CONTEXT_RETRACTION_REASON
            quarantined.append(
                {
                    "frameId": coerce_text(frame.get("frameId")),
                    "turnId": coerce_text(frame.get("turnId")),
                    "sessionKey": coerce_text(frame.get("sessionKey")),
                    "messageId": coerce_text(frame.get("messageId")),
                    "createdAt": coerce_text(frame.get("createdAt")),
                }
            )
        updated_frames.append(frame)
    if frames and quarantined:
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger_path.write_text(
            "".join(json.dumps(item, ensure_ascii=True, sort_keys=True) + "\n" for item in updated_frames),
            encoding="utf-8",
        )
    state = refresh_visible_transcript_state(workspace, updated_frames)
    return {
        "status": "PASS",
        "quarantinedCount": len(quarantined),
        "quarantinedFrames": quarantined,
        "state": state,
        "ledgerPath": str(VISIBLE_TRANSCRIPT_LEDGER_REL),
        "statePath": str(VISIBLE_TRANSCRIPT_STATE_REL),
    }


def default_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_visible_transcript_state_v1",
        "available": True,
        "latestFrame": {},
        "latestOperatorFrame": {},
        "latestMeAnnaFrame": {},
        "recentFrames": [],
        "retractedRecentFrameIds": [],
        "retractedRecentCount": 0,
        "summary": "No visible transcript frames recorded yet.",
        "ledgerPath": str(VISIBLE_TRANSCRIPT_LEDGER_REL),
        "statePath": str(VISIBLE_TRANSCRIPT_STATE_REL),
        "lastUpdatedAt": "",
    }


def load_state(workspace: pathlib.Path) -> dict[str, Any]:
    state = default_state()
    payload = read_json(workspace / VISIBLE_TRANSCRIPT_STATE_REL, {})
    if isinstance(payload, dict):
        state.update(payload)
    state["ledgerPath"] = str(VISIBLE_TRANSCRIPT_LEDGER_REL)
    state["statePath"] = str(VISIBLE_TRANSCRIPT_STATE_REL)
    return state


def record_visible_frame(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    frame = normalize_frame(payload)
    if not frame["visibleText"]:
        return {}
    ledger_path = workspace / VISIBLE_TRANSCRIPT_LEDGER_REL
    try:
        existing_frames = read_jsonl(ledger_path)
    except Exception:
        existing_frames = []
    normalized_frames = [normalize_frame(item) for item in existing_frames if isinstance(item, dict)]
    for index, existing in enumerate(normalized_frames):
        if not isinstance(existing, dict):
            continue
        existing_turn_id = coerce_text(existing.get("turnId"))
        frame_turn_id = coerce_text(frame.get("turnId"))
        if existing_turn_id and frame_turn_id and existing_turn_id != frame_turn_id:
            continue
        if coerce_text(existing.get("speaker")) != frame["speaker"]:
            continue
        existing_delivery_id = coerce_text(existing.get("deliveryMessageId"))
        frame_delivery_id = coerce_text(frame.get("deliveryMessageId"))
        existing_message_id = coerce_text(existing.get("messageId"))
        frame_message_id = coerce_text(frame.get("messageId"))
        existing_source_id = coerce_text(existing.get("sourceMessageId"))
        frame_source_id = coerce_text(frame.get("sourceMessageId"))
        same_visible_text = coerce_text(existing.get("visibleText")) == frame["visibleText"]
        same_delivery_identity = bool(
            (frame_delivery_id and frame_delivery_id in {existing_delivery_id, existing_message_id})
            or (frame_message_id and frame_message_id in {existing_delivery_id, existing_message_id})
            or (frame_source_id and frame_source_id == existing_source_id)
        )
        if same_visible_text or same_delivery_identity:
            if existing_delivery_id and frame_delivery_id and existing_delivery_id != frame_delivery_id:
                continue
            if not (existing_delivery_id or frame_delivery_id):
                if existing_message_id and frame_message_id and existing_message_id != frame_message_id:
                    continue
                if existing_source_id and frame_source_id and existing_source_id != frame_source_id:
                    continue

            merged = dict(existing)
            delivery_id = frame_delivery_id or existing_delivery_id
            if delivery_id:
                for prior_id in (existing_message_id, frame_message_id):
                    if prior_id and prior_id != delivery_id and not coerce_text(merged.get("sourceMessageId")):
                        merged["sourceMessageId"] = prior_id
                merged["messageId"] = delivery_id
                merged["deliveryMessageId"] = delivery_id
                merged["deliveryReceiptAt"] = coerce_text(frame.get("deliveryReceiptAt")) or coerce_text(existing.get("deliveryReceiptAt"))
            else:
                if not coerce_text(merged.get("messageId")) and frame_message_id:
                    merged["messageId"] = frame_message_id
                if not coerce_text(merged.get("sourceMessageId")) and (frame_source_id or existing_source_id):
                    merged["sourceMessageId"] = frame_source_id or existing_source_id
            if not coerce_text(merged.get("sessionKey")) and coerce_text(frame.get("sessionKey")):
                merged["sessionKey"] = coerce_text(frame.get("sessionKey"))
            if not coerce_text(merged.get("turnId")) and frame_turn_id:
                merged["turnId"] = frame_turn_id
            if coerce_text(frame.get("channel")) == "telegram" or coerce_text(existing.get("channel")) == "telegram":
                merged["channel"] = "telegram"
            elif coerce_text(frame.get("channel")) and coerce_text(existing.get("channel")) in {"", "other"}:
                merged["channel"] = coerce_text(frame.get("channel"))
            if not coerce_text(merged.get("sourceLane")) and coerce_text(frame.get("sourceLane")):
                merged["sourceLane"] = coerce_text(frame.get("sourceLane"))
            if not coerce_text(merged.get("sourceRole")) and coerce_text(frame.get("sourceRole")):
                merged["sourceRole"] = coerce_text(frame.get("sourceRole"))
            for provenance_key in ("truthStatus", "provenanceClass", "supersededBy", "retractionReason"):
                if coerce_text(frame.get(provenance_key)):
                    merged[provenance_key] = coerce_text(frame.get(provenance_key))
            normalized_frames[index] = normalize_frame(merged)
            ledger_path.parent.mkdir(parents=True, exist_ok=True)
            ledger_path.write_text(
                "".join(json.dumps(item, ensure_ascii=True, sort_keys=True) + "\n" for item in normalized_frames),
                encoding="utf-8",
            )
            refresh_visible_transcript_state(workspace, normalized_frames)
            return normalized_frames[index]
    append_jsonl(ledger_path, frame)
    refresh_visible_transcript_state(workspace, read_jsonl(ledger_path))
    return frame


def refresh_visible_transcript_state(workspace: pathlib.Path, frames: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    normalized: list[dict[str, Any]] = []
    for item in frames if isinstance(frames, list) else read_jsonl(workspace / VISIBLE_TRANSCRIPT_LEDGER_REL):
        if not isinstance(item, dict):
            continue
        frame = normalize_frame(item)
        if frame.get("visibleText"):
            normalized.append(frame)
    state = load_state(workspace)
    recent_all = list(reversed(normalized[-24:]))
    active_recent = [item for item in recent_all if not frame_is_retracted(item)]
    retracted_recent = [item for item in recent_all if frame_is_retracted(item)]
    latest = active_recent[0] if active_recent else {}
    state["latestFrame"] = latest
    state["latestOperatorFrame"] = next((item for item in active_recent if item.get("speaker") == "operator"), {})
    state["latestMeAnnaFrame"] = next((item for item in active_recent if item.get("speaker") == "me_anna"), {})
    state["recentFrames"] = active_recent
    state["retractedRecentFrameIds"] = [
        coerce_text(item.get("frameId"))
        for item in retracted_recent
        if coerce_text(item.get("frameId"))
    ]
    state["retractedRecentCount"] = len(retracted_recent)
    state["summary"] = (
        f"{latest.get('speaker')} visible frame: {latest.get('visibleText')}"
        if latest
        else "No visible transcript frames recorded yet."
    )
    state["summaryPreview"] = normalize_preview(state["summary"], 240)
    state["lastUpdatedAt"] = coerce_text(latest.get("createdAt")) if latest else now_iso()
    state["ledgerPath"] = str(VISIBLE_TRANSCRIPT_LEDGER_REL)
    state["statePath"] = str(VISIBLE_TRANSCRIPT_STATE_REL)
    write_json(workspace / VISIBLE_TRANSCRIPT_STATE_REL, state)
    return state


def attach_me_anna_delivery_receipt(
    workspace: pathlib.Path,
    *,
    turn_id: str,
    session_key: str = "",
    text: str = "",
    delivery_message_id: str,
    channel: str = "telegram",
    delivered_at: str = "",
    allow_create_if_missing: bool = True,
) -> dict[str, Any]:
    delivery_id = coerce_text(delivery_message_id)
    if not delivery_id:
        return {"status": "FAIL", "reason": "delivery_message_id_required", "updated": False}
    normalized_turn_id = coerce_text(turn_id)
    if not normalized_turn_id:
        return {"status": "FAIL", "reason": "turn_id_required", "updated": False}
    target_text = coerce_text(text)
    frames = read_jsonl(workspace / VISIBLE_TRANSCRIPT_LEDGER_REL)
    updated_frames: list[dict[str, Any]] = []
    matched_frame: dict[str, Any] = {}
    same_turn_me_anna_frame_seen = False
    same_turn_text_mismatch: dict[str, Any] = {}
    updated = False
    for raw in frames:
        if not isinstance(raw, dict):
            continue
        frame = normalize_frame(raw)
        same_turn_me_anna = (
            coerce_text(frame.get("turnId")) == normalized_turn_id
            and coerce_text(frame.get("speaker")) == "me_anna"
        )
        if same_turn_me_anna:
            same_turn_me_anna_frame_seen = True
        if same_turn_me_anna and target_text and coerce_text(frame.get("visibleText")) != target_text:
            same_turn_text_mismatch = {
                "frameId": coerce_text(frame.get("frameId")),
                "turnId": normalized_turn_id,
                "expectedPreview": normalize_preview(frame.get("visibleText"), 240),
                "actualPreview": normalize_preview(target_text, 240),
            }
        if same_turn_me_anna and (not target_text or coerce_text(frame.get("visibleText")) == target_text):
            previous_message_id = coerce_text(frame.get("messageId"))
            if previous_message_id and previous_message_id != delivery_id and not coerce_text(frame.get("sourceMessageId")):
                frame["sourceMessageId"] = previous_message_id
            frame["messageId"] = delivery_id
            frame["deliveryMessageId"] = delivery_id
            frame["channel"] = resolve_visible_channel(
                session_key=session_key or frame.get("sessionKey"),
                source_surface=channel,
                fallback=frame.get("channel"),
            )
            frame["sessionKey"] = coerce_text(frame.get("sessionKey")) or coerce_text(session_key)
            frame["deliveryReceiptAt"] = coerce_text(delivered_at) or now_iso()
            matched_frame = frame
            updated = True
        updated_frames.append(frame)
    if updated:
        ledger_path = workspace / VISIBLE_TRANSCRIPT_LEDGER_REL
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger_path.write_text(
            "".join(json.dumps(item, ensure_ascii=True, sort_keys=True) + "\n" for item in updated_frames),
            encoding="utf-8",
        )
        state = refresh_visible_transcript_state(workspace, updated_frames)
        return {
            "status": "PASS",
            "reason": "delivery_receipt_attached",
            "updated": True,
            "created": False,
            "deliveryMessageId": delivery_id,
            "frame": matched_frame,
            "state": state,
        }
    if same_turn_text_mismatch:
        return {
            "status": "FAIL",
            "reason": "delivery_receipt_text_mismatch",
            "updated": False,
            "created": False,
            "deliveryMessageId": delivery_id,
            "mismatch": same_turn_text_mismatch,
        }
    if same_turn_me_anna_frame_seen and not target_text:
        return {
            "status": "FAIL",
            "reason": "matching_me_anna_frame_not_found",
            "updated": False,
            "created": False,
            "deliveryMessageId": delivery_id,
        }
    if not allow_create_if_missing:
        return {
            "status": "FAIL",
            "reason": "matching_me_anna_frame_not_found",
            "updated": False,
            "created": False,
            "deliveryMessageId": delivery_id,
        }
    if target_text:
        frame = record_me_anna_frame(
            workspace,
            turn_id=normalized_turn_id,
            session_key=session_key,
            text=target_text,
            channel=channel,
            delivery_message_id=delivery_id,
            delivery_receipt_at=delivered_at or now_iso(),
            created_at=delivered_at or now_iso(),
        )
        return {
            "status": "PASS" if frame else "FAIL",
            "reason": "delivery_receipt_frame_created" if frame else "delivery_receipt_frame_missing",
            "updated": bool(frame),
            "created": bool(frame),
            "deliveryMessageId": delivery_id,
            "frame": frame,
            "state": load_state(workspace),
        }
    return {
        "status": "FAIL",
        "reason": "matching_me_anna_frame_not_found",
        "updated": False,
        "deliveryMessageId": delivery_id,
    }

def record_operator_frame(
    workspace: pathlib.Path,
    *,
    turn_id: str,
    session_key: str,
    text: str,
    channel: str = "operator_visible",
    message_id: str = "",
    created_at: str = "",
) -> dict[str, Any]:
    return record_visible_frame(
        workspace,
        {
            "turnId": turn_id,
            "sessionKey": session_key,
            "messageId": message_id,
            "channel": resolve_visible_channel(session_key=session_key, source_surface=channel),
            "speaker": "operator",
            "visibleText": text,
            "visibilityClass": "visible_operator",
            "sourceLane": "operator",
            "sourceRole": "operator",
            "answerFrameKind": "operator_message",
            "createdAt": created_at or now_iso(),
        },
    )


def record_me_anna_frame(
    workspace: pathlib.Path,
    *,
    turn_id: str = "",
    session_key: str = "",
    text: str,
    channel: str = "telegram",
    message_id: str = "",
    delivery_message_id: str = "",
    source_message_id: str = "",
    source_lane: str = "main",
    source_role: str = "main_visible",
    delivery_receipt_at: str = "",
    created_at: str = "",
) -> dict[str, Any]:
    residue = classify_internal_residue(text, source_lane=source_lane, source_role=source_role, visibility_class="operator_visible")
    delivery_id = coerce_text(delivery_message_id)
    source_id = coerce_text(source_message_id)
    frame_message_id = delivery_id or coerce_text(message_id)
    return record_visible_frame(
        workspace,
        {
            "turnId": turn_id,
            "sessionKey": session_key,
            "messageId": frame_message_id,
            "deliveryMessageId": delivery_id,
            "deliveryReceiptAt": coerce_text(delivery_receipt_at),
            "sourceMessageId": source_id or (coerce_text(message_id) if delivery_id else ""),
            "channel": resolve_visible_channel(session_key=session_key, source_surface=channel),
            "speaker": "me_anna",
            "visibleText": text,
            "visibilityClass": "leaked_internal_residue" if residue != "none" else "visible_me_anna",
            "internalResidueClass": residue,
            "sourceLane": source_lane,
            "sourceRole": source_role if residue == "none" else "internal_residue",
            "answerFrameKind": "notice_explanation" if residue != "none" else "answer",
            "createdAt": created_at or now_iso(),
        },
    )


def compact_frame(frame: dict[str, Any]) -> dict[str, Any]:
    item = normalize_frame(frame)
    return {
        "frameId": item["frameId"],
        "turnId": item["turnId"],
        "sessionKey": item["sessionKey"],
        "messageId": item["messageId"],
        "deliveryMessageId": coerce_text(item.get("deliveryMessageId")),
        "sourceMessageId": coerce_text(item.get("sourceMessageId")),
        "channel": item["channel"],
        "speaker": item["speaker"],
        "visibleText": item["visibleText"],
        "visibilityClass": item["visibilityClass"],
        "internalResidueClass": item["internalResidueClass"],
        "answerFrameKind": item["answerFrameKind"],
        "truthStatus": item["truthStatus"],
        "provenanceClass": item["provenanceClass"],
        "supersededBy": item["supersededBy"],
        "retractionReason": item["retractionReason"],
        "createdAt": item["createdAt"],
    }


def frame_anchor(frame: dict[str, Any], *, anchor_kind: str, offset_field: str, offset_value: int) -> dict[str, Any]:
    return {
        "anchorId": f"{anchor_kind}:{coerce_int(offset_value, 0)}:{coerce_text(frame.get('frameId'))}",
        "anchorKind": anchor_kind,
        "frameId": coerce_text(frame.get("frameId")),
        "turnId": coerce_text(frame.get("turnId")),
        "speaker": coerce_text(frame.get("speaker")),
        "visibilityClass": coerce_text(frame.get("visibilityClass")),
        "internalResidueClass": coerce_text(frame.get("internalResidueClass")),
        "truthStatus": coerce_text(frame.get("truthStatus")),
        "provenanceClass": coerce_text(frame.get("provenanceClass")),
        "supersededBy": coerce_text(frame.get("supersededBy")),
        "retractionReason": coerce_text(frame.get("retractionReason")),
        "offsetField": offset_field,
        "offsetValue": coerce_int(offset_value, 0),
        "messageId": coerce_text(frame.get("messageId")),
        "deliveryMessageId": coerce_text(frame.get("deliveryMessageId")),
        "sourceMessageId": coerce_text(frame.get("sourceMessageId")),
        "channel": coerce_text(frame.get("channel")),
        "createdAt": coerce_text(frame.get("createdAt")),
        "visibleText": coerce_text(frame.get("visibleText")),
        "visibleTextPreview": normalize_preview(frame.get("visibleText"), 500),
    }


def visible_transcript_deck(workspace: pathlib.Path, *, session_key: str = "", limit: int = 12) -> dict[str, Any]:
    state = load_state(workspace)
    frames = [item for item in (state.get("recentFrames") if isinstance(state.get("recentFrames"), list) else []) if isinstance(item, dict)]
    state_retracted_frame_ids = [
        coerce_text(item)
        for item in (state.get("retractedRecentFrameIds") if isinstance(state.get("retractedRecentFrameIds"), list) else [])
        if coerce_text(item)
    ]
    if session_key:
        session_frames = [item for item in frames if coerce_text(item.get("sessionKey")) == session_key]
        if session_frames:
            frames = session_frames
    compact = [compact_frame(item) for item in frames[: max(1, coerce_int(limit, 12))]]
    me_anna_ordinal = 0
    operator_ordinal = 0
    visible_frame_by_offset: list[dict[str, Any]] = []
    me_anna_frame_by_offset: list[dict[str, Any]] = []
    operator_frame_by_offset: list[dict[str, Any]] = []
    leaked_internal_residue_frames: list[dict[str, Any]] = []
    retracted_frame_by_offset: list[dict[str, Any]] = []
    for offset, frame in enumerate(compact):
        retracted = frame_is_retracted(frame)
        frame["visibleFrameOffset"] = offset
        frame["discoursePosition"] = "current_visible_frame" if offset == 0 else f"previous_visible_frame_{offset}"
        anchor = frame_anchor(
            frame,
            anchor_kind="retracted_visible_frame" if retracted else "visible_frame",
            offset_field="visibleFrameOffset",
            offset_value=offset,
        )
        if retracted:
            retracted_frame_by_offset.append(anchor)
        else:
            visible_frame_by_offset.append(anchor)
        speaker = coerce_text(frame.get("speaker"))
        if speaker == "me_anna" and not retracted:
            me_anna_ordinal += 1
            frame["sameSpeakerFrameOffset"] = me_anna_ordinal
            frame["meAnnaAnswerOffset"] = me_anna_ordinal
            frame["speakerDiscoursePosition"] = f"me_anna_visible_answer_{me_anna_ordinal}"
            me_anna_frame_by_offset.append(frame_anchor(frame, anchor_kind="previous_me_anna_frame", offset_field="meAnnaAnswerOffset", offset_value=me_anna_ordinal))
        elif speaker == "operator" and not retracted:
            operator_ordinal += 1
            frame["sameSpeakerFrameOffset"] = operator_ordinal
            frame["operatorMessageOffset"] = operator_ordinal
            frame["speakerDiscoursePosition"] = f"operator_visible_message_{operator_ordinal}"
            operator_frame_by_offset.append(frame_anchor(frame, anchor_kind="previous_operator_frame", offset_field="operatorMessageOffset", offset_value=operator_ordinal))
        else:
            frame["sameSpeakerFrameOffset"] = 0
            frame["speakerDiscoursePosition"] = "retracted_visible_frame" if retracted else "unknown_speaker_visible_frame"
        if coerce_text(frame.get("visibilityClass")) == "leaked_internal_residue":
            leaked_internal_residue_frames.append(frame_anchor(frame, anchor_kind="internal_leak_residue", offset_field="visibleFrameOffset", offset_value=offset))
    current_frame = compact[0] if compact else {}
    active_compact = [item for item in compact if not frame_is_retracted(item)]
    prior_frames = active_compact[1:] if active_compact and coerce_text(active_compact[0].get("speaker")) == "operator" else active_compact
    previous_visible_frame = prior_frames[0] if prior_frames else {}
    previous_me_anna_frame = next((item for item in prior_frames if coerce_text(item.get("speaker")) == "me_anna"), {})
    second_previous_me_anna_frame = next(
        (item for item in prior_frames if coerce_text(item.get("speaker")) == "me_anna" and coerce_int(item.get("meAnnaAnswerOffset"), 0) >= 2),
        {},
    )
    previous_operator_frame = next((item for item in prior_frames if coerce_text(item.get("speaker")) == "operator"), {})
    second_previous_operator_frame = next(
        (item for item in prior_frames if coerce_text(item.get("speaker")) == "operator" and coerce_int(item.get("operatorMessageOffset"), 0) >= 2),
        {},
    )
    second_previous_visible_frame = prior_frames[1] if len(prior_frames) > 1 else {}
    leak_count = sum(1 for item in compact if item.get("visibilityClass") == "leaked_internal_residue")
    return {
        "available": True,
        "ledgerId": f"visible-transcript:{coerce_text(session_key) or 'global'}",
        "frameCount": len(compact),
        "leakedInternalResidueCount": leak_count,
        "frames": compact,
        "deicticCenter": {
            "speaker": "operator",
            "addressee": "me_anna",
            "utteranceTime": coerce_text(current_frame.get("createdAt")) or now_iso(),
            "utterancePlace": coerce_text(current_frame.get("channel")) or "unknown",
            "currentFrameId": coerce_text(current_frame.get("frameId")),
            "sessionKey": coerce_text(session_key),
        },
        "ordinalAnchors": {
            "visibleFrameByOffset": visible_frame_by_offset,
            "meAnnaFrameByOffset": me_anna_frame_by_offset,
            "operatorFrameByOffset": operator_frame_by_offset,
            "leakedInternalResidueFrames": leaked_internal_residue_frames,
            "retractedFrameByOffset": retracted_frame_by_offset,
        },
        "deicticAnchor": {
            "currentOperatorFrameId": coerce_text(current_frame.get("frameId")) if coerce_text(current_frame.get("speaker")) == "operator" else "",
            "previousVisibleFrameId": coerce_text(previous_visible_frame.get("frameId")),
            "secondPreviousVisibleFrameId": coerce_text(second_previous_visible_frame.get("frameId")),
            "previousMeAnnaFrameId": coerce_text(previous_me_anna_frame.get("frameId")),
            "secondPreviousMeAnnaFrameId": coerce_text(second_previous_me_anna_frame.get("frameId")),
            "previousOperatorFrameId": coerce_text(previous_operator_frame.get("frameId")),
            "secondPreviousOperatorFrameId": coerce_text(second_previous_operator_frame.get("frameId")),
            "previousVisibleText": coerce_text(previous_visible_frame.get("visibleText")),
            "secondPreviousVisibleText": coerce_text(second_previous_visible_frame.get("visibleText")),
            "previousMeAnnaText": coerce_text(previous_me_anna_frame.get("visibleText")),
            "secondPreviousMeAnnaText": coerce_text(second_previous_me_anna_frame.get("visibleText")),
            "previousOperatorText": coerce_text(previous_operator_frame.get("visibleText")),
            "secondPreviousOperatorText": coerce_text(second_previous_operator_frame.get("visibleText")),
            "visibleFrameByOffset": visible_frame_by_offset,
            "meAnnaFrameByOffset": me_anna_frame_by_offset,
            "operatorFrameByOffset": operator_frame_by_offset,
            "leakedInternalResidueFrameIds": [coerce_text(item.get("frameId")) for item in leaked_internal_residue_frames if coerce_text(item.get("frameId"))],
            "retractedFrameIds": list(
                dict.fromkeys(
                    [coerce_text(item.get("frameId")) for item in retracted_frame_by_offset if coerce_text(item.get("frameId"))]
                    + state_retracted_frame_ids
                )
            ),
        },
        "latestFrameId": coerce_text((compact[0] if compact else {}).get("frameId")),
        "summary": " / ".join(
            f"{item.get('speaker')}:{item.get('visibleText')}"
            for item in active_compact[:3]
            if coerce_text(item.get("visibleText"))
        ),
        "summaryPreview": normalize_preview(
            " / ".join(
                f"{item.get('speaker')}:{item.get('visibleText')}"
                for item in active_compact[:3]
                if coerce_text(item.get("visibleText"))
            ),
            500,
        ),
        "statePath": str(VISIBLE_TRANSCRIPT_STATE_REL),
        "ledgerPath": str(VISIBLE_TRANSCRIPT_LEDGER_REL),
    }


def visible_transcript_coverage_report(workspace: pathlib.Path) -> dict[str, Any]:
    frames = read_jsonl(workspace / VISIBLE_TRANSCRIPT_LEDGER_REL)
    telegram_operator = 0
    telegram_me_anna = 0
    telegram_sessions: set[str] = set()
    missing_message_ids = 0
    telegram_me_anna_delivery_receipts = 0
    mismatched_channel_frames: list[dict[str, Any]] = []
    for raw in frames:
        raw_payload = raw if isinstance(raw, dict) else {}
        frame = normalize_frame(raw_payload)
        session_key = coerce_text(frame.get("sessionKey"))
        raw_channel = coerce_text(raw_payload.get("channel")).lower()
        channel = raw_channel or coerce_text(frame.get("channel"))
        speaker = coerce_text(frame.get("speaker"))
        session_is_telegram = "telegram" in session_key.lower()
        if channel == "telegram" or session_is_telegram:
            if session_key:
                telegram_sessions.add(session_key)
            if not coerce_text(frame.get("messageId")):
                missing_message_ids += 1
        if channel == "telegram" and speaker == "operator":
            telegram_operator += 1
        if channel == "telegram" and speaker == "me_anna":
            telegram_me_anna += 1
            if coerce_text(frame.get("deliveryMessageId")) or coerce_text(frame.get("messageId")):
                telegram_me_anna_delivery_receipts += 1
        if session_is_telegram and raw_channel != "telegram":
            mismatched_channel_frames.append(
                {
                    "frameId": coerce_text(frame.get("frameId")),
                    "turnId": coerce_text(frame.get("turnId")),
                    "sessionKey": session_key,
                    "speaker": speaker,
                    "channel": raw_channel or "missing",
                    "resolvedChannel": coerce_text(frame.get("channel")),
                    "messageId": coerce_text(frame.get("messageId")),
                    "createdAt": coerce_text(frame.get("createdAt")),
                }
            )
    return {
        "kind": "visible_transcript_telegram_coverage_report_v1",
        "available": True,
        "ledgerPath": str(VISIBLE_TRANSCRIPT_LEDGER_REL),
        "totalFrameCount": len(frames),
        "telegramOperatorFrameCount": telegram_operator,
        "telegramMeAnnaFrameCount": telegram_me_anna,
        "telegramMeAnnaDeliveryReceiptCount": telegram_me_anna_delivery_receipts,
        "telegramSessionCount": len(telegram_sessions),
        "telegramMissingMessageIdCount": missing_message_ids,
        "telegramMismatchedChannelCount": len(mismatched_channel_frames),
        "telegramMismatchedChannelFrames": mismatched_channel_frames[:24],
        "generatedAt": now_iso(),
    }
