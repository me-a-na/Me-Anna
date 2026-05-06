#!/usr/bin/env python3
"""Controller-owned outbound action state and Telegram-first reconcile helpers."""

from __future__ import annotations

import json
import pathlib
import re
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any
import me_anna_scheduled_due_task_contract
import me_anna_procedural_schema_registry
import me_anna_visibility_contract
try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover
    ZoneInfo = None  # type: ignore[assignment]


OUTBOUND_ACTION_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "outbound-action-state.json"
OUTBOUND_ACTION_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "outbound-action-events.jsonl"
OUTBOUND_ACTION_PROOFS_DIR_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "outbound-action-proofs"

ACTION_KINDS = ("long_silence_checkin", "timed_commitment", "bounded_followup")
ACTION_STATES = ("pending", "eligible", "queued", "sent", "blocked", "expired", "cancelled", "failed")
TELEGRAM_CHANNEL = "telegram"
DEFAULT_FOLLOWUP_WINDOW_MINUTES = 24 * 60
DEFAULT_OUTBOUND_TIMEZONE = "Europe/Bucharest"
DEFERRED_TASK_PACKET_KIND = "me_anna_deferred_operator_message_task_v1"
DEFERRED_LIVE_TURN_TASK_CLASS = "deferred_live_turn_due_task"
DEFERRED_LIVE_TURN_EXECUTOR_KEY = "main_ctl_deferred_turn"
OUTBOUND_LANE_CLASSES = ("live_turn",)
OUTBOUND_ACTION_RECENT_SENT_KEEP = 12
OUTBOUND_ACTION_RECENT_TERMINAL_KEEP = 24
OUTBOUND_ACTION_RECENT_EXPIRED_KEEP = 8
REVIEW_PENDING_BLOCKED_REASONS = {
    "pending_backvoice_review",
    "pending_main_review",
}
ACTION_STATE_PRIORITY = {
    "sent": 8,
    "queued": 7,
    "eligible": 6,
    "blocked": 5,
    "pending": 4,
    "failed": 3,
    "expired": 2,
    "cancelled": 1,
}
NUMBER_WORDS = {
    "a": 1,
    "an": 1,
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
}
NUMBER_TOKEN_PATTERN = r"(?:\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty)"
ABSOLUTE_TIMEZONE_HINTS = {
    "bucharest time": "Europe/Bucharest",
    "bucharest": "Europe/Bucharest",
    "romanian time": "Europe/Bucharest",
    "romania time": "Europe/Bucharest",
    "europe/bucharest": "Europe/Bucharest",
    "utc time": "UTC",
    "utc": "UTC",
    "gmt": "UTC",
    "local time": DEFAULT_OUTBOUND_TIMEZONE,
    "your time": DEFAULT_OUTBOUND_TIMEZONE,
}


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_origin_class(value: Any, default: str = "operator") -> str:
    return me_anna_visibility_contract.normalize_origin_class(value, default)


def normalize_visibility_class(value: Any, default: str = "operator_visible") -> str:
    return me_anna_visibility_contract.normalize_visibility_class(value, default)


def normalize_origin_ref(value: Any) -> str:
    return me_anna_visibility_contract.normalize_origin_ref(value)


def visible_in_normal_surfaces(origin_class: Any, visibility_class: Any, *, include_synthetic: bool = False) -> bool:
    return me_anna_visibility_contract.visible_in_normal_surfaces(
        origin_class,
        visibility_class,
        include_synthetic=include_synthetic,
    )


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def normalize_task_prompt_text(value: Any, max_chars: int = 6000) -> str:
    text = coerce_text(value)
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[:max_chars]


def deferred_live_turn_prompt_from_scheduled_request(value: Any) -> str:
    if isinstance(value, dict):
        return me_anna_scheduled_due_task_contract.live_turn_task_prompt_from_contract(value)
    prompt = normalize_task_prompt_text(value, 5600)
    if not prompt:
        return ""
    contract = me_anna_scheduled_due_task_contract.build_scheduled_due_task_contract(
        content_mode=me_anna_scheduled_due_task_contract.CONTENT_MODE_MAIN_CTL_LIVE_TURN,
        original_prompt_text=prompt,
        task_prompt_text=prompt,
        answer_subject_text=prompt,
    )
    return me_anna_scheduled_due_task_contract.live_turn_task_prompt_from_contract(contract)


def scheduled_request_requires_live_turn(content_directive_class: Any) -> bool:
    if isinstance(content_directive_class, dict):
        policy = me_anna_scheduled_due_task_contract.contract_executor_policy(content_directive_class)
        return coerce_text(policy.get("executorKey")) == DEFERRED_LIVE_TURN_EXECUTOR_KEY
    return True


def text_hash(value: str) -> str:
    import hashlib

    return hashlib.sha1(str(value or "").encode("utf-8", errors="replace")).hexdigest()


def coerce_string_list(value: Any, *, max_items: int = 12) -> list[str]:
    if not isinstance(value, list):
        return []
    out: list[str] = []
    for item in value:
        text = coerce_text(item)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


def parse_iso(value: Any) -> datetime | None:
    text = coerce_text(value)
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except Exception:
        return None


def default_deferred_task_packet() -> dict[str, Any]:
    return {
        "kind": DEFERRED_TASK_PACKET_KIND,
        "packetId": "",
        "taskClass": DEFERRED_LIVE_TURN_TASK_CLASS,
        "contentMode": "main_ctl_live_turn",
        "contentDirectiveClass": "",
        "contentDirectiveText": "",
        "literalMessageText": "",
        "taskPromptText": "",
        "answerSubjectText": "",
        "dueProtocolInstruction": "",
        "taskPromptMode": "",
        "externalReferencePolicy": "open_external_reference_surface_when_needed",
        "allowExternalReference": False,
        "scheduledDueTaskContract": {},
        "originalPromptText": "",
        "canonicalPromptText": "",
        "rawTransportPrompt": "",
        "canonicalIntentSummary": "",
        "late": False,
        "lateBySeconds": 0,
        "dueWindowMissed": False,
        "deliveryTimingClass": "",
        "laneClass": "",
        "supersessionKey": "",
        "parallelGroupKey": "",
        "executorLane": "main_ctl_live_turn",
        "executorKey": DEFERRED_LIVE_TURN_EXECUTOR_KEY,
        "replyCountsAsDispatch": False,
        "timezoneBasis": DEFAULT_OUTBOUND_TIMEZONE,
        "sourceSurface": "",
        "messageTimestamp": "",
        "sourceTurnId": "",
        "sourceDirectiveId": "",
        "originClass": "operator",
        "visibilityClass": "operator_visible",
        "originRef": "",
        "proceduralSchemaId": "",
        "createdAt": "",
        "lastRealizationAt": "",
        "lastRealizationStatus": "",
    }


def normalize_deferred_task_packet(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    out = {**default_deferred_task_packet(), **payload}
    if coerce_text(out.get("kind")) != DEFERRED_TASK_PACKET_KIND:
        out["kind"] = DEFERRED_TASK_PACKET_KIND
    packet_id = coerce_text(out.get("packetId"))
    if not packet_id:
        seed = "|".join(
            [
                coerce_text(out.get("originalPromptText")),
                coerce_text(out.get("canonicalIntentSummary")),
                coerce_text(out.get("sourceTurnId")),
                coerce_text(out.get("sourceDirectiveId")),
            ]
        )
        packet_id = f"dpt-{text_hash(seed)[:12]}" if seed else ""
    out["packetId"] = packet_id
    contract_payload = out.get("scheduledDueTaskContract") if isinstance(out.get("scheduledDueTaskContract"), dict) else {}
    scheduled_contract = (
        me_anna_scheduled_due_task_contract.normalize_scheduled_due_task_contract(contract_payload)
        if contract_payload
        else {}
    )
    task_class = coerce_text(out.get("taskClass"))
    if scheduled_contract and bool(scheduled_contract.get("valid")):
        task_class = coerce_text(scheduled_contract.get("taskClass"))
    if task_class != DEFERRED_LIVE_TURN_TASK_CLASS:
        task_class = DEFERRED_LIVE_TURN_TASK_CLASS
    out["taskClass"] = task_class
    if not scheduled_contract:
        scheduled_contract = me_anna_scheduled_due_task_contract.build_scheduled_due_task_contract(
            content_mode=me_anna_scheduled_due_task_contract.CONTENT_MODE_MAIN_CTL_LIVE_TURN,
            original_prompt_text=out.get("originalPromptText") or out.get("canonicalPromptText") or out.get("literalMessageText"),
            task_prompt_text=out.get("answerSubjectText") or out.get("taskPromptText") or out.get("canonicalPromptText") or out.get("originalPromptText") or out.get("literalMessageText"),
            answer_subject_text=out.get("answerSubjectText") or out.get("taskPromptText") or out.get("literalMessageText"),
            source_turn_id=out.get("sourceTurnId"),
            source_directive_id=out.get("sourceDirectiveId"),
            source_surface=out.get("sourceSurface"),
            timezone_basis=out.get("timezoneBasis"),
            external_reference_policy=out.get("externalReferencePolicy"),
            allow_external_reference=bool(out.get("allowExternalReference")),
        )
    task_prompt = normalize_task_prompt_text(
        scheduled_contract.get("taskPromptText")
        or scheduled_contract.get("answerSubjectText")
        or out.get("taskPromptText")
        or out.get("canonicalPromptText")
        or out.get("originalPromptText")
        or out.get("canonicalIntentSummary")
        or out.get("literalMessageText")
    )
    answer_subject = normalize_task_prompt_text(
        out.get("answerSubjectText")
        or scheduled_contract.get("answerSubjectText")
        or scheduled_contract.get("taskPromptText")
        or out.get("literalMessageText")
        or out.get("canonicalPromptText")
        or out.get("originalPromptText")
    )
    out["contentMode"] = "main_ctl_live_turn"
    out["contentDirectiveClass"] = ""
    out["contentDirectiveText"] = ""
    out["literalMessageText"] = ""
    out["taskPromptText"] = task_prompt
    out["answerSubjectText"] = answer_subject
    out["dueProtocolInstruction"] = coerce_text(scheduled_contract.get("dueProtocolInstruction")) or me_anna_scheduled_due_task_contract.due_time_protocol_instruction()
    out["taskPromptMode"] = coerce_text(out.get("taskPromptMode")) or "fresh_main_ctl_due_turn"
    out["externalReferencePolicy"] = coerce_text(out.get("externalReferencePolicy")) or "open_external_reference_surface_when_needed"
    out["allowExternalReference"] = bool(out.get("allowExternalReference"))
    out["scheduledDueTaskContract"] = scheduled_contract
    out["originalPromptText"] = normalize_task_prompt_text(out.get("originalPromptText") or task_prompt)
    out["canonicalPromptText"] = normalize_task_prompt_text(out.get("canonicalPromptText") or task_prompt)
    out["rawTransportPrompt"] = normalize_task_prompt_text(out.get("rawTransportPrompt") or task_prompt)
    out["canonicalIntentSummary"] = normalize_preview(out.get("canonicalIntentSummary") or task_prompt, 280)
    out["late"] = bool(out.get("late"))
    out["lateBySeconds"] = max(0, int(float(out.get("lateBySeconds") or 0)))
    out["dueWindowMissed"] = bool(out.get("dueWindowMissed"))
    out["deliveryTimingClass"] = coerce_text(out.get("deliveryTimingClass"))
    out["laneClass"] = "live_turn"
    out["supersessionKey"] = coerce_text(out.get("supersessionKey"))
    out["parallelGroupKey"] = coerce_text(out.get("parallelGroupKey"))
    out["executorLane"] = "main_ctl_live_turn"
    out["executorKey"] = DEFERRED_LIVE_TURN_EXECUTOR_KEY
    out["replyCountsAsDispatch"] = bool(out.get("replyCountsAsDispatch"))
    out["timezoneBasis"] = coerce_text(out.get("timezoneBasis")) or DEFAULT_OUTBOUND_TIMEZONE
    out["sourceSurface"] = coerce_text(out.get("sourceSurface"))
    out["messageTimestamp"] = coerce_text(out.get("messageTimestamp"))
    out["sourceTurnId"] = coerce_text(out.get("sourceTurnId"))
    out["sourceDirectiveId"] = coerce_text(out.get("sourceDirectiveId"))
    out["originClass"] = normalize_origin_class(out.get("originClass"), "operator")
    out["visibilityClass"] = normalize_visibility_class(out.get("visibilityClass"), "operator_visible")
    out["originRef"] = normalize_origin_ref(out.get("originRef"))
    out["proceduralSchemaId"] = (
        coerce_text(out.get("proceduralSchemaId"))
        or me_anna_procedural_schema_registry.due_task_class_schema_id(out.get("taskClass"))
    )
    out["createdAt"] = coerce_text(out.get("createdAt"))
    out["lastRealizationAt"] = coerce_text(out.get("lastRealizationAt"))
    out["lastRealizationStatus"] = coerce_text(out.get("lastRealizationStatus"))
    return out


def extract_content_directive(prompt: str) -> dict[str, str]:
    return {
        "contentDirectiveClass": "",
        "contentDirectiveText": "",
        "introducer": "",
    }


def outbound_lane_class_for_directive(content_directive_class: Any, action_kind: Any) -> str:
    return "live_turn"


def build_deferred_task_packet(
    *,
    prompt: str,
    canonical_prompt_text: str = "",
    raw_transport_prompt: str = "",
    timezone_basis: str,
    source_turn_id: str,
    source_directive_id: str,
    canonical_intent_summary: str,
    reply_counts_as_dispatch: bool,
    lane_class: str = "",
    supersession_key: str = "",
    parallel_group_key: str = "",
    source_surface: str = "",
    message_timestamp: str = "",
    origin_class: str = "operator",
    visibility_class: str = "operator_visible",
    origin_ref: str = "",
    task_class: str = DEFERRED_LIVE_TURN_TASK_CLASS,
    executor_key: str = DEFERRED_LIVE_TURN_EXECUTOR_KEY,
    task_prompt_text: str = "",
    answer_subject_text: str = "",
    literal_message_text: str = "",
    scheduled_due_task_contract: dict[str, Any] | None = None,
    task_prompt_mode: str = "",
    external_reference_policy: str = "open_external_reference_surface_when_needed",
    allow_external_reference: bool = False,
) -> dict[str, Any]:
    canonical_prompt = strip_outbound_transport_residue(canonical_prompt_text or prompt)
    live_turn = True
    explicit_literal_text = coerce_text(literal_message_text) or me_anna_scheduled_due_task_contract.quoted_literal_message_text(canonical_prompt)
    if scheduled_due_task_contract:
        contract = me_anna_scheduled_due_task_contract.normalize_scheduled_due_task_contract(scheduled_due_task_contract)
    else:
        contract = me_anna_scheduled_due_task_contract.build_scheduled_due_task_contract(
            content_mode=me_anna_scheduled_due_task_contract.CONTENT_MODE_MAIN_CTL_LIVE_TURN,
            original_prompt_text=canonical_prompt or prompt,
            task_prompt_text=task_prompt_text or answer_subject_text or canonical_prompt or prompt or explicit_literal_text,
            answer_subject_text=answer_subject_text or task_prompt_text or canonical_prompt or prompt or explicit_literal_text,
            source_turn_id=source_turn_id,
            source_directive_id=source_directive_id,
            source_surface=source_surface,
            timezone_basis=timezone_basis,
            external_reference_policy=external_reference_policy,
            allow_external_reference=bool(allow_external_reference),
        )
    policy = me_anna_scheduled_due_task_contract.contract_executor_policy(contract) if contract else {}
    literal_text = ""
    resolved_lane_class = "live_turn"
    seed = "|".join(
        [
            canonical_prompt,
            canonical_intent_summary,
            source_turn_id,
            source_directive_id,
            explicit_literal_text,
            DEFERRED_LIVE_TURN_TASK_CLASS,
            coerce_text(task_prompt_text or answer_subject_text),
        ]
    )
    return normalize_deferred_task_packet(
        {
            "packetId": f"dpt-{text_hash(seed)[:12]}",
            "taskClass": DEFERRED_LIVE_TURN_TASK_CLASS,
            "contentDirectiveClass": "",
            "contentDirectiveText": "",
            "literalMessageText": "",
            "taskPromptText": coerce_text((contract or {}).get("taskPromptText")) or coerce_text((contract or {}).get("answerSubjectText")),
            "answerSubjectText": coerce_text((contract or {}).get("answerSubjectText")),
            "dueProtocolInstruction": coerce_text((contract or {}).get("dueProtocolInstruction")),
            "taskPromptMode": task_prompt_mode,
            "externalReferencePolicy": external_reference_policy,
            "allowExternalReference": bool(allow_external_reference),
            "scheduledDueTaskContract": contract if contract else {},
            "originalPromptText": canonical_prompt or prompt,
            "canonicalPromptText": canonical_prompt,
            "rawTransportPrompt": raw_transport_prompt or prompt,
            "canonicalIntentSummary": canonical_intent_summary or prompt,
            "laneClass": resolved_lane_class,
            "supersessionKey": supersession_key,
            "parallelGroupKey": parallel_group_key,
            "timezoneBasis": timezone_basis,
            "sourceSurface": source_surface,
            "messageTimestamp": message_timestamp,
            "sourceTurnId": source_turn_id,
            "sourceDirectiveId": source_directive_id,
            "originClass": normalize_origin_class(origin_class, "operator"),
            "visibilityClass": normalize_visibility_class(visibility_class, "operator_visible"),
            "originRef": normalize_origin_ref(origin_ref),
            "replyCountsAsDispatch": bool(reply_counts_as_dispatch),
            "executorKey": DEFERRED_LIVE_TURN_EXECUTOR_KEY,
            "executorLane": "main_ctl_live_turn",
            "createdAt": now_iso(),
        }
    )


def synthesize_deferred_task_packet(action: dict[str, Any]) -> dict[str, Any]:
    current = action if isinstance(action, dict) else {}
    action_id = coerce_text(current.get("actionId"))
    prompt_text = coerce_text(current.get("summary"))
    seed = "|".join(
        [
            action_id,
            prompt_text,
            coerce_text(current.get("sourceTurnId")),
            coerce_text(current.get("sourceDirectiveId")),
        ]
    )
    packet = build_deferred_task_packet(
        prompt=prompt_text,
        canonical_prompt_text=coerce_text(current.get("canonicalPromptText")) or prompt_text,
        raw_transport_prompt=coerce_text(current.get("rawTransportPrompt")) or prompt_text,
        timezone_basis=DEFAULT_OUTBOUND_TIMEZONE,
        source_turn_id=coerce_text(current.get("sourceTurnId")),
        source_directive_id=coerce_text(current.get("sourceDirectiveId")),
        canonical_intent_summary=prompt_text,
        reply_counts_as_dispatch=False,
        lane_class=coerce_text(current.get("laneClass")),
        supersession_key=coerce_text(current.get("supersessionKey")),
        parallel_group_key=coerce_text(current.get("parallelGroupKey")),
        source_surface=coerce_text(current.get("sourceSurface")),
        message_timestamp=coerce_text(current.get("messageTimestamp")),
        origin_class=normalize_origin_class(current.get("originClass"), "operator"),
        visibility_class=normalize_visibility_class(current.get("visibilityClass"), "operator_visible"),
        origin_ref=normalize_origin_ref(current.get("originRef")),
    )
    if not coerce_text(packet.get("packetId")) and seed:
        packet["packetId"] = f"dpt-{text_hash(seed)[:12]}"
    if not coerce_text(packet.get("createdAt")):
        packet["createdAt"] = coerce_text(current.get("createdAt")) or now_iso()
    return normalize_deferred_task_packet(packet)


def deferred_task_packet_for_action(action: dict[str, Any]) -> dict[str, Any]:
    current = action if isinstance(action, dict) else {}
    packet = current.get("deferredTaskPacket") if isinstance(current.get("deferredTaskPacket"), dict) else {}
    if packet:
        return normalize_deferred_task_packet(packet)
    if coerce_text(current.get("actionKind")) != "timed_commitment":
        return {}
    return synthesize_deferred_task_packet(current)


def ensure_parent(path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json_file(path: pathlib.Path, payload: Any) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    import me_anna_jsonl_retention

    me_anna_jsonl_retention.append_jsonl_with_retention(path, payload)


def text_hash(text: str) -> str:
    import hashlib

    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def default_dispatch_slot() -> dict[str, Any]:
    return {
        "slotId": "",
        "index": 0,
        "notBefore": "",
        "dueBy": "",
        "late": False,
        "lateBySeconds": 0,
        "dueWindowMissed": False,
        "deliveryTimingClass": "",
        "state": "pending",
        "operatorMessageId": "",
        "deliveryQueueId": "",
        "proofPath": "",
        "messageText": "",
        "messageTextPolicy": "",
        "attemptedAt": "",
        "sentAt": "",
        "blockedReason": "",
        "failureClass": "",
    }


def normalize_dispatch_slot(value: Any, *, action_id: str, index: int) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    base = default_dispatch_slot()
    out = {**base, **payload}
    out["slotId"] = coerce_text(out.get("slotId")) or f"{action_id or 'slot'}-{index + 1}"
    out["index"] = max(0, int(out.get("index") or index))
    out["notBefore"] = coerce_text(out.get("notBefore"))
    out["dueBy"] = coerce_text(out.get("dueBy"))
    out["late"] = bool(out.get("late"))
    out["lateBySeconds"] = max(0, int(float(out.get("lateBySeconds") or 0)))
    out["dueWindowMissed"] = bool(out.get("dueWindowMissed"))
    out["deliveryTimingClass"] = coerce_text(out.get("deliveryTimingClass"))
    state = coerce_text(out.get("state")).lower()
    out["state"] = state if state in ACTION_STATES else "pending"
    out["operatorMessageId"] = coerce_text(out.get("operatorMessageId"))
    out["deliveryQueueId"] = coerce_text(out.get("deliveryQueueId"))
    out["proofPath"] = coerce_text(out.get("proofPath"))
    out["messageText"] = normalize_preview(out.get("messageText"), 220)
    out["messageTextPolicy"] = coerce_text(out.get("messageTextPolicy"))
    out["attemptedAt"] = coerce_text(out.get("attemptedAt"))
    out["sentAt"] = coerce_text(out.get("sentAt"))
    out["blockedReason"] = coerce_text(out.get("blockedReason"))
    out["failureClass"] = coerce_text(out.get("failureClass"))
    return out


def normalize_action_ref(value: Any) -> str:
    text = coerce_text(value)
    if not text:
        return ""
    text = re.sub(r"^(?:oa-)+", "oa-", text)
    return "" if text == "oa-" else text


def slot_counts_as_sent(slot: dict[str, Any] | None) -> bool:
    item = slot if isinstance(slot, dict) else {}
    return coerce_text(item.get("state")) == "sent" and bool(coerce_text(item.get("proofPath")))


def slot_lateness_metadata(slot: dict[str, Any] | None, *, current_time: datetime | None = None) -> dict[str, Any]:
    item = slot if isinstance(slot, dict) else {}
    now_dt = (current_time or datetime.now(timezone.utc)).astimezone(timezone.utc)
    due_dt = parse_iso(item.get("dueBy"))
    if due_dt is None:
        return {
            "late": False,
            "lateBySeconds": 0,
            "dueWindowMissed": False,
            "deliveryTimingClass": "on_time_or_no_due_by",
        }
    late_by = max(0, int((now_dt - due_dt.astimezone(timezone.utc)).total_seconds()))
    if late_by <= 0:
        return {
            "late": False,
            "lateBySeconds": 0,
            "dueWindowMissed": False,
            "deliveryTimingClass": "on_time",
        }
    return {
        "late": True,
        "lateBySeconds": late_by,
        "dueWindowMissed": True,
        "deliveryTimingClass": "late_catchup",
    }


def apply_slot_lateness_metadata(slot: dict[str, Any], *, current_time: datetime | None = None) -> dict[str, Any]:
    metadata = slot_lateness_metadata(slot, current_time=current_time)
    slot["late"] = bool(metadata.get("late"))
    slot["lateBySeconds"] = max(0, int(metadata.get("lateBySeconds") or 0))
    slot["dueWindowMissed"] = bool(metadata.get("dueWindowMissed"))
    slot["deliveryTimingClass"] = coerce_text(metadata.get("deliveryTimingClass"))
    return slot


def first_nonempty_slot_field(slots: list[dict[str, Any]], field: str) -> str:
    for item in slots:
        if not isinstance(item, dict):
            continue
        text = coerce_text(item.get(field))
        if text:
            return text
    return ""


def derive_action_aggregate(action: dict[str, Any], slots: list[dict[str, Any]]) -> dict[str, Any]:
    desired_dispatches = max(1, int(action.get("desiredDispatchCount") or 1))
    completed_dispatches = len([item for item in slots if slot_counts_as_sent(item)])
    unproven_sent_slots = [
        item
        for item in slots
        if isinstance(item, dict) and coerce_text(item.get("state")) == "sent" and not slot_counts_as_sent(item)
    ]
    top_level_state = coerce_text(action.get("state")) or "pending"
    permission_state = coerce_text(action.get("permissionState"))
    if top_level_state == "blocked" and permission_state != "active":
        top_level_state = "blocked"
    elif top_level_state in {"cancelled", "expired", "failed"}:
        top_level_state = top_level_state
    elif completed_dispatches >= desired_dispatches and completed_dispatches > 0:
        top_level_state = "sent"
    elif any(coerce_text(item.get("state")) == "queued" for item in slots if isinstance(item, dict)):
        top_level_state = "queued"
    elif any(coerce_text(item.get("state")) == "eligible" for item in slots if isinstance(item, dict)):
        top_level_state = "eligible"
    elif any(coerce_text(item.get("state")) == "pending" for item in slots if isinstance(item, dict)):
        top_level_state = "pending"
    elif any(coerce_text(item.get("state")) == "blocked" for item in slots if isinstance(item, dict)):
        top_level_state = "blocked"
    elif any(coerce_text(item.get("state")) == "failed" for item in slots if isinstance(item, dict)):
        top_level_state = "failed"
    elif any(coerce_text(item.get("state")) == "expired" for item in slots if isinstance(item, dict)):
        top_level_state = "expired"
    elif any(coerce_text(item.get("state")) == "cancelled" for item in slots if isinstance(item, dict)):
        top_level_state = "cancelled"
    elif unproven_sent_slots:
        top_level_state = "queued" if any(coerce_text(item.get("operatorMessageId")) or coerce_text(item.get("deliveryQueueId")) for item in unproven_sent_slots) else "pending"
    return {
        "completedDispatchCount": completed_dispatches,
        "lastOperatorMessageId": first_nonempty_slot_field(slots, "operatorMessageId") or coerce_text(action.get("lastOperatorMessageId")),
        "deliveryQueueId": first_nonempty_slot_field(slots, "deliveryQueueId") or coerce_text(action.get("deliveryQueueId")),
        "proofPath": first_nonempty_slot_field(slots, "proofPath") or coerce_text(action.get("proofPath")),
        "blockedReason": first_nonempty_slot_field(slots, "blockedReason") or coerce_text(action.get("blockedReason")),
        "failureClass": first_nonempty_slot_field(slots, "failureClass"),
        "state": top_level_state,
    }


def slot_review_pending(slot: dict[str, Any] | None) -> bool:
    item = slot if isinstance(slot, dict) else {}
    return (
        coerce_text(item.get("state")) == "blocked"
        and coerce_text(item.get("blockedReason")) in REVIEW_PENDING_BLOCKED_REASONS
        and bool(coerce_text(item.get("deliveryQueueId")))
    )


def action_review_grace_active(action: dict[str, Any] | None, *, current_time: datetime) -> bool:
    item = normalize_action_record(action if isinstance(action, dict) else {})
    grace_dt = parse_iso(item.get("graceExpiresAt"))
    return bool(grace_dt and grace_dt >= current_time.astimezone(timezone.utc))


def action_record_sort_key(action: dict[str, Any]) -> tuple[datetime, int, int, int, int]:
    item = action if isinstance(action, dict) else {}
    slots = item.get("dispatchSchedule") if isinstance(item.get("dispatchSchedule"), list) else []
    state = coerce_text(item.get("state"))
    anchor_dt = parse_iso(item.get("updatedAt")) or parse_iso(item.get("createdAt")) or datetime.fromtimestamp(0, tz=timezone.utc)
    if state == "expired":
        anchor_dt = parse_iso(item.get("dueBy")) or anchor_dt
    return (
        anchor_dt,
        ACTION_STATE_PRIORITY.get(state, 0),
        int(item.get("completedDispatchCount") or 0),
        len([slot for slot in slots if isinstance(slot, dict) and coerce_text(slot.get("proofPath"))]),
        len(slots),
    )


def dedupe_actions(actions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for item in sorted(actions, key=action_record_sort_key, reverse=True):
        action = normalize_action_record(item)
        action_id = normalize_action_ref(action.get("actionId"))
        action["actionId"] = action_id
        if action_id and action_id in seen_ids:
            continue
        if action_id:
            seen_ids.add(action_id)
        out.append(action)
    return out


def prune_actions_for_live_state(actions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    active = [
        item
        for item in actions
        if coerce_text(item.get("state")) in {"pending", "eligible", "queued", "blocked"}
    ]
    recent_sent = sorted(
        [
            item
            for item in actions
            if coerce_text(item.get("state")) == "sent" and bool(coerce_text(item.get("proofPath")))
        ],
        key=action_record_sort_key,
        reverse=True,
    )[:OUTBOUND_ACTION_RECENT_SENT_KEEP]
    recent_expired = sorted(
        [
            item
            for item in actions
            if coerce_text(item.get("state")) == "expired"
        ],
        key=action_record_sort_key,
        reverse=True,
    )[:OUTBOUND_ACTION_RECENT_EXPIRED_KEEP]
    recent_terminal_other = sorted(
        [
            item
            for item in actions
            if coerce_text(item.get("state")) in {"failed", "cancelled"}
        ],
        key=action_record_sort_key,
        reverse=True,
    )[:OUTBOUND_ACTION_RECENT_TERMINAL_KEEP]
    pruned = dedupe_actions([*active, *recent_sent, *recent_expired, *recent_terminal_other])
    pruned.sort(key=action_record_sort_key, reverse=True)
    return pruned


def default_action_record() -> dict[str, Any]:
    return {
        "actionId": "",
        "actionKind": "",
        "laneClass": "",
        "supersessionKey": "",
        "parallelGroupKey": "",
        "sessionKey": "",
        "sourceDirectiveId": "",
        "sourceTurnId": "",
        "sourceCommitmentId": "",
        "canonicalPromptText": "",
        "rawTransportPrompt": "",
        "sourceSurface": "",
        "messageTimestamp": "",
        "channel": TELEGRAM_CHANNEL,
        "permissionState": "unknown",
        "reviewRequirementClass": "none",
        "priority": 0,
        "notBefore": "",
        "dueBy": "",
        "desiredDispatchCount": 1,
        "completedDispatchCount": 0,
        "cooldownUntil": "",
        "late": False,
        "lateBySeconds": 0,
        "dueWindowMissed": False,
        "deliveryTimingClass": "",
        "state": "pending",
        "blockedReason": "",
        "lastOperatorMessageId": "",
        "deliveryQueueId": "",
        "proofPath": "",
        "summary": "",
        "proceduralSchemaId": "",
        "dispatchSchedule": [],
        "deferredTaskPacket": {},
        "createdAt": "",
        "updatedAt": "",
        "supersededByActionId": "",
        "cancelledReason": "",
        "sourceKind": "",
        "originClass": "operator",
        "visibilityClass": "operator_visible",
        "originRef": "",
        "preparationState": "none",
        "preparedTitle": "",
        "preparedMessage": "",
        "preparedWhyNow": "",
        "preparedBoundedNextAction": "",
        "preparedBackvoiceReviewId": "",
        "preparedMainReviewId": "",
        "preparedAt": "",
        "graceExpiresAt": "",
    }


def normalize_action_record(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    base = default_action_record()
    out = {**base, **payload}
    action_kind = coerce_text(out.get("actionKind"))
    out["actionKind"] = action_kind if action_kind in ACTION_KINDS else ""
    lane_class = coerce_text(out.get("laneClass")).lower()
    if lane_class not in OUTBOUND_LANE_CLASSES:
        lane_class = "live_turn" if out["actionKind"] in ACTION_KINDS else ""
    elif out["actionKind"] in ACTION_KINDS:
        lane_class = "live_turn"
    out["laneClass"] = lane_class
    out["supersessionKey"] = coerce_text(out.get("supersessionKey"))
    out["parallelGroupKey"] = coerce_text(out.get("parallelGroupKey")) or "|".join(
        item for item in [coerce_text(out.get("sessionKey")), out["laneClass"]] if item
    )
    action_id = normalize_action_ref(out.get("actionId"))
    if not action_id and (out["actionKind"] or coerce_text(out.get("summary"))):
        action_id = f"oa-{text_hash('|'.join([out['actionKind'], coerce_text(out.get('sourceTurnId')), coerce_text(out.get('summary'))]))[:12]}"
    out["actionId"] = action_id
    out["sessionKey"] = coerce_text(out.get("sessionKey"))
    out["sourceDirectiveId"] = coerce_text(out.get("sourceDirectiveId"))
    out["sourceTurnId"] = coerce_text(out.get("sourceTurnId"))
    out["sourceCommitmentId"] = coerce_text(out.get("sourceCommitmentId"))
    out["canonicalPromptText"] = normalize_preview(out.get("canonicalPromptText"), 700)
    out["rawTransportPrompt"] = normalize_preview(out.get("rawTransportPrompt"), 700)
    out["sourceSurface"] = coerce_text(out.get("sourceSurface"))
    out["messageTimestamp"] = coerce_text(out.get("messageTimestamp"))
    out["channel"] = coerce_text(out.get("channel")) or TELEGRAM_CHANNEL
    out["permissionState"] = coerce_text(out.get("permissionState")) or "unknown"
    out["reviewRequirementClass"] = coerce_text(out.get("reviewRequirementClass")) or "none"
    out["priority"] = max(0, int(out.get("priority") or 0))
    out["notBefore"] = coerce_text(out.get("notBefore"))
    out["dueBy"] = coerce_text(out.get("dueBy"))
    out["desiredDispatchCount"] = max(1, int(out.get("desiredDispatchCount") or 1))
    out["completedDispatchCount"] = max(0, int(out.get("completedDispatchCount") or 0))
    out["cooldownUntil"] = coerce_text(out.get("cooldownUntil"))
    out["late"] = bool(out.get("late"))
    out["lateBySeconds"] = max(0, int(float(out.get("lateBySeconds") or 0)))
    out["dueWindowMissed"] = bool(out.get("dueWindowMissed"))
    out["deliveryTimingClass"] = coerce_text(out.get("deliveryTimingClass"))
    state = coerce_text(out.get("state")).lower()
    out["state"] = state if state in ACTION_STATES else "pending"
    out["blockedReason"] = coerce_text(out.get("blockedReason"))
    out["lastOperatorMessageId"] = coerce_text(out.get("lastOperatorMessageId"))
    out["deliveryQueueId"] = coerce_text(out.get("deliveryQueueId"))
    out["proofPath"] = coerce_text(out.get("proofPath"))
    out["summary"] = normalize_preview(out.get("summary"), 220)
    out["deferredTaskPacket"] = deferred_task_packet_for_action(out)
    out["proceduralSchemaId"] = (
        coerce_text(out.get("proceduralSchemaId"))
        or me_anna_procedural_schema_registry.action_kind_schema_id(out.get("actionKind"))
    )
    schedule = out.get("dispatchSchedule") if isinstance(out.get("dispatchSchedule"), list) else []
    normalized_schedule = [
        normalize_dispatch_slot(item, action_id=action_id, index=index)
        for index, item in enumerate(schedule)
        if isinstance(item, dict)
    ]
    if not normalized_schedule and action_id:
        normalized_schedule = [
            normalize_dispatch_slot(
                {
                    "index": 0,
                    "notBefore": out["notBefore"],
                    "dueBy": out["dueBy"],
                    "state": out["state"] if out["state"] in {"queued", "sent"} else "pending",
                    "operatorMessageId": out["lastOperatorMessageId"],
                    "deliveryQueueId": out["deliveryQueueId"],
                    "proofPath": out["proofPath"],
                },
                action_id=action_id,
                index=0,
            )
        ]
    out["dispatchSchedule"] = normalized_schedule
    if out["laneClass"] == "live_turn":
        for slot in out["dispatchSchedule"]:
            if not isinstance(slot, dict):
                continue
            slot_state = coerce_text(slot.get("state"))
            if slot_state not in {"queued", "sent"}:
                slot["messageText"] = ""
                slot["messageTextPolicy"] = "realize_from_main_ctl_at_due_time"
    aggregate = derive_action_aggregate(out, normalized_schedule)
    out["completedDispatchCount"] = min(
        int(aggregate.get("completedDispatchCount") or 0),
        max(1, len(normalized_schedule) or out["desiredDispatchCount"]),
    )
    out["lastOperatorMessageId"] = coerce_text(aggregate.get("lastOperatorMessageId")) or out["lastOperatorMessageId"]
    out["deliveryQueueId"] = coerce_text(aggregate.get("deliveryQueueId")) or out["deliveryQueueId"]
    out["proofPath"] = coerce_text(aggregate.get("proofPath")) or out["proofPath"]
    out["blockedReason"] = coerce_text(aggregate.get("blockedReason")) or out["blockedReason"]
    out["state"] = coerce_text(aggregate.get("state")) or out["state"]
    late_slots = [item for item in normalized_schedule if isinstance(item, dict) and bool(item.get("late"))]
    out["late"] = bool(late_slots) or bool(out.get("late"))
    out["lateBySeconds"] = max([max(0, int(item.get("lateBySeconds") or 0)) for item in late_slots] or [int(out["lateBySeconds"] or 0)])
    out["dueWindowMissed"] = bool(late_slots) or bool(out.get("dueWindowMissed"))
    if late_slots:
        out["deliveryTimingClass"] = "late_catchup"
    out["createdAt"] = coerce_text(out.get("createdAt")) or now_iso()
    out["updatedAt"] = coerce_text(out.get("updatedAt")) or out["createdAt"]
    out["supersededByActionId"] = normalize_action_ref(out.get("supersededByActionId"))
    out["cancelledReason"] = coerce_text(out.get("cancelledReason"))
    out["sourceKind"] = coerce_text(out.get("sourceKind"))
    out["originClass"] = normalize_origin_class(out.get("originClass"), "operator")
    out["visibilityClass"] = normalize_visibility_class(out.get("visibilityClass"), "operator_visible")
    out["originRef"] = normalize_origin_ref(out.get("originRef"))
    out["preparationState"] = coerce_text(out.get("preparationState")) or "none"
    out["preparedTitle"] = normalize_preview(out.get("preparedTitle"), 220)
    out["preparedMessage"] = normalize_preview(out.get("preparedMessage"), 400)
    out["preparedWhyNow"] = normalize_preview(out.get("preparedWhyNow"), 220)
    out["preparedBoundedNextAction"] = normalize_preview(out.get("preparedBoundedNextAction"), 220)
    out["preparedBackvoiceReviewId"] = coerce_text(out.get("preparedBackvoiceReviewId"))
    out["preparedMainReviewId"] = coerce_text(out.get("preparedMainReviewId"))
    out["preparedAt"] = coerce_text(out.get("preparedAt"))
    out["graceExpiresAt"] = coerce_text(out.get("graceExpiresAt"))
    return out


def default_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_outbound_action_state_v1",
        "actions": [],
        "summary": "No outbound actions are currently active.",
        "statePath": str(OUTBOUND_ACTION_STATE_REL),
        "eventsPath": str(OUTBOUND_ACTION_EVENTS_REL),
        "proofsDir": str(OUTBOUND_ACTION_PROOFS_DIR_REL),
        "lastUpdatedAt": "",
    }


def normalize_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    actions = [
        normalize_action_record(item)
        for item in (payload.get("actions") if isinstance(payload.get("actions"), list) else [])
        if isinstance(item, dict)
    ]
    actions = prune_actions_for_live_state(dedupe_actions(actions))
    active = [item for item in actions if coerce_text(item.get("state")) in {"pending", "eligible", "queued", "blocked"}]
    summary = normalize_preview(payload.get("summary"), 220)
    if not summary:
        summary = f"{len(active)} outbound action(s) remain active." if active else "No outbound actions are currently active."
    return {
        "kind": coerce_text(payload.get("kind")) or "me_anna_outbound_action_state_v1",
        "actions": actions[:160],
        "summary": summary,
        "statePath": str(OUTBOUND_ACTION_STATE_REL),
        "eventsPath": str(OUTBOUND_ACTION_EVENTS_REL),
        "proofsDir": str(OUTBOUND_ACTION_PROOFS_DIR_REL),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def load_state(workspace: pathlib.Path) -> dict[str, Any]:
    state = read_json(workspace / OUTBOUND_ACTION_STATE_REL, {})
    normalized = normalize_state(state)
    if normalized != state:
        write_json_file(workspace / OUTBOUND_ACTION_STATE_REL, normalized)
    return normalized


def write_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    current = load_state(workspace)
    current.update(payload if isinstance(payload, dict) else {})
    current["lastUpdatedAt"] = now_iso()
    normalized = normalize_state(current)
    write_json_file(workspace / OUTBOUND_ACTION_STATE_REL, normalized)
    return normalized


def append_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventType": coerce_text((payload or {}).get("eventType")) or "outbound_action_event",
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        "actionId": coerce_text((payload or {}).get("actionId")),
        "actionKind": coerce_text((payload or {}).get("actionKind")),
        "state": coerce_text((payload or {}).get("state")),
        "summary": normalize_preview((payload or {}).get("summary"), 220),
        "sourceRef": coerce_text((payload or {}).get("sourceRef")),
    }
    append_jsonl(workspace / OUTBOUND_ACTION_EVENTS_REL, event)
    try:
        import me_anna_spacetime_journal as spacetime_journal

        spacetime_journal.append_spacetime_event(
            workspace,
            {
                "stream": "outbound_action",
                "event_type": event["eventType"],
                "occurred_at": event["createdAt"],
                "recorded_at": now_iso(),
                "lane": "main_lane",
                "organ_key": "main_lane",
                "action_id": event["actionId"],
                "source_ref": event["sourceRef"],
                "summary": event["summary"],
                "payload_json": event,
            },
        )
    except Exception:
        pass
    return event


def proof_path(workspace: pathlib.Path, action_id: str, slot_id: str) -> pathlib.Path:
    return workspace / OUTBOUND_ACTION_PROOFS_DIR_REL / f"{action_id}-{slot_id}.json"


def write_proof(workspace: pathlib.Path, action: dict[str, Any], slot: dict[str, Any], payload: dict[str, Any]) -> str:
    path = proof_path(workspace, coerce_text(action.get("actionId")), coerce_text(slot.get("slotId")))
    telegram_message_id = coerce_text(payload.get("telegramMessageId"))
    delivery_message_id = coerce_text(payload.get("deliveryMessageId")) or telegram_message_id
    proof = {
        "kind": "me_anna_outbound_action_proof_v1",
        "actionId": coerce_text(action.get("actionId")),
        "actionKind": coerce_text(action.get("actionKind")),
        "slotId": coerce_text(slot.get("slotId")),
        "attemptedAt": coerce_text(payload.get("attemptedAt")) or now_iso(),
        "channel": coerce_text(payload.get("channel")) or TELEGRAM_CHANNEL,
        "notBefore": coerce_text(slot.get("notBefore")),
        "dueBy": coerce_text(slot.get("dueBy")),
        "late": bool(payload.get("late") if "late" in payload else slot.get("late")),
        "lateBySeconds": max(0, int(float(payload.get("lateBySeconds") if "lateBySeconds" in payload else slot.get("lateBySeconds") or 0))),
        "dueWindowMissed": bool(payload.get("dueWindowMissed") if "dueWindowMissed" in payload else slot.get("dueWindowMissed")),
        "deliveryTimingClass": coerce_text(payload.get("deliveryTimingClass")) or coerce_text(slot.get("deliveryTimingClass")),
        "operatorMessageId": coerce_text(payload.get("operatorMessageId")),
        "deliveryQueueId": coerce_text(payload.get("deliveryQueueId")),
        "deliveryStatus": coerce_text(payload.get("deliveryStatus")),
        "sentAt": coerce_text(payload.get("sentAt")),
        "telegramMessageId": telegram_message_id,
        "deliveryMessageId": delivery_message_id,
        "deliveryReceiptAt": coerce_text(payload.get("deliveryReceiptAt")),
        "blockedReason": coerce_text(payload.get("blockedReason")),
        "failureClass": coerce_text(payload.get("failureClass")),
        "sourceTurnId": coerce_text(action.get("sourceTurnId")),
        "sourceDirectiveId": coerce_text(action.get("sourceDirectiveId")),
        "summary": normalize_preview(payload.get("summary"), 220) or normalize_preview(action.get("summary"), 220),
    }
    write_json_file(path, proof)
    return str(path.relative_to(workspace)).replace("\\", "/")


def directives_contact_active(directives_state: dict[str, Any] | None) -> tuple[bool, str]:
    state = directives_state if isinstance(directives_state, dict) else {}
    active = state.get("activeDirectives") if isinstance(state.get("activeDirectives"), list) else []
    for item in active:
        if not isinstance(item, dict):
            continue
        if coerce_text(item.get("domain")) == "contact_initiation" and coerce_text(item.get("status")) == "active":
            return True, coerce_text(item.get("directiveId"))
    directives = state.get("directives") if isinstance(state.get("directives"), list) else []
    for item in directives:
        if not isinstance(item, dict):
            continue
        if coerce_text(item.get("domain")) == "contact_initiation" and coerce_text(item.get("status")) == "active":
            return True, coerce_text(item.get("directiveId"))
    return False, ""


def prompt_grants_contact_permission(prompt: str) -> bool:
    lowered = normalize_outbound_prompt(prompt)
    return any(
        phrase in lowered
        for phrase in (
            "you may contact me",
            "you can contact me",
            "you have permission to contact me",
            "you are permitted to contact me",
            "permitted to contact me",
            "you are free to contact me",
            "you may message me",
        )
    )


def parse_small_count_token(token: str) -> int:
    normalized = normalize_outbound_prompt(token).replace("-", " ")
    parts = [part for part in normalized.split() if part]
    if not parts:
        return 0
    if len(parts) == 1:
        part = parts[0]
        if part.isdigit():
            return max(0, int(part))
        return max(0, int(NUMBER_WORDS.get(part, 0)))
    if len(parts) == 2:
        left = int(NUMBER_WORDS.get(parts[0], 0))
        right = int(NUMBER_WORDS.get(parts[1], 0))
        if left >= 20 and 0 < right < 10:
            return left + right
    return 0


def resolve_timezone_name(prompt: str, default_timezone: str = DEFAULT_OUTBOUND_TIMEZONE) -> str:
    lowered = normalize_outbound_prompt(prompt)
    for marker, tz_name in ABSOLUTE_TIMEZONE_HINTS.items():
        if marker in lowered:
            if tz_name == DEFAULT_OUTBOUND_TIMEZONE and marker in {"local time", "your time"}:
                return coerce_text(default_timezone) or DEFAULT_OUTBOUND_TIMEZONE
            return tz_name
    return coerce_text(default_timezone) or DEFAULT_OUTBOUND_TIMEZONE


def resolve_timezone_info(prompt: str, default_timezone: str = DEFAULT_OUTBOUND_TIMEZONE) -> tuple[str, Any]:
    tz_name = resolve_timezone_name(prompt, default_timezone)
    if ZoneInfo is not None:
        try:
            return tz_name, ZoneInfo(tz_name)
        except Exception:
            pass
    return "UTC", timezone.utc


def parse_absolute_clock_request(
    prompt: str,
    *,
    reference_time_iso: str = "",
    default_timezone: str = DEFAULT_OUTBOUND_TIMEZONE,
) -> dict[str, Any]:
    lowered = normalize_outbound_prompt(prompt)
    tz_name, tzinfo = resolve_timezone_info(prompt, default_timezone)
    reference_dt = parse_iso(reference_time_iso) or datetime.now(timezone.utc)
    local_reference = reference_dt.astimezone(tzinfo)

    patterns = (
        r"\b(today|tomorrow)\s+at\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b",
        r"\bat\s+(\d{1,2}):(\d{2})\s*(am|pm)?\b",
        r"\bat\s+(\d{1,2})\s*(am|pm)\b",
        r"\b(today|tomorrow)\s+at\s+(\d{1,2})\b",
    )
    match = None
    matched_pattern = ""
    for pattern in patterns:
        match = re.search(pattern, lowered)
        if match:
            matched_pattern = pattern
            break
    if not match:
        return {
            "matched": False,
            "resolved": False,
            "timezoneBasis": tz_name,
            "absoluteTimeIso": "",
            "windowEndAt": "",
            "reason": "",
            "clarificationQuestion": "",
            "localClockText": "",
        }

    day_hint = ""
    hour_text = ""
    minute_text = ""
    ampm_text = ""
    groups = match.groups()
    if matched_pattern == patterns[0]:
        day_hint, hour_text, minute_text, ampm_text = groups
    elif matched_pattern == patterns[1]:
        hour_text, minute_text, ampm_text = groups
    elif matched_pattern == patterns[2]:
        hour_text, ampm_text = groups
        minute_text = "00"
    elif matched_pattern == patterns[3]:
        day_hint, hour_text = groups
        minute_text = "00"

    hour = int(hour_text or 0)
    minute = int(minute_text or 0)
    if minute < 0 or minute > 59:
        return {
            "matched": True,
            "resolved": False,
            "timezoneBasis": tz_name,
            "absoluteTimeIso": "",
            "windowEndAt": "",
            "reason": "invalid_minute",
            "clarificationQuestion": "Please restate the exact wall-clock minute in one sentence.",
            "localClockText": "",
        }
    if ampm_text:
        if hour < 1 or hour > 12:
            return {
                "matched": True,
                "resolved": False,
                "timezoneBasis": tz_name,
                "absoluteTimeIso": "",
                "windowEndAt": "",
                "reason": "invalid_clock_hour",
                "clarificationQuestion": "Please restate the exact wall-clock hour in one sentence.",
                "localClockText": "",
            }
        if hour == 12:
            hour = 0 if ampm_text == "am" else 12
        elif ampm_text == "pm":
            hour += 12
    elif ":" in match.group(0):
        if hour < 0 or hour > 23:
            return {
                "matched": True,
                "resolved": False,
                "timezoneBasis": tz_name,
                "absoluteTimeIso": "",
                "windowEndAt": "",
                "reason": "invalid_clock_hour",
                "clarificationQuestion": "Please restate the exact wall-clock hour in one sentence.",
                "localClockText": "",
            }
    elif day_hint:
        if hour < 0 or hour > 23:
            return {
                "matched": True,
                "resolved": False,
                "timezoneBasis": tz_name,
                "absoluteTimeIso": "",
                "windowEndAt": "",
                "reason": "invalid_clock_hour",
                "clarificationQuestion": "Please restate the exact wall-clock hour in one sentence.",
                "localClockText": "",
            }
    else:
        return {
            "matched": True,
            "resolved": False,
            "timezoneBasis": tz_name,
            "absoluteTimeIso": "",
            "windowEndAt": "",
            "reason": "ambiguous_clock_hour",
            "clarificationQuestion": "Please restate the exact clock time with minutes or am/pm in one sentence.",
            "localClockText": "",
        }

    target_date = local_reference.date()
    if day_hint == "tomorrow":
        target_date = target_date + timedelta(days=1)
    target_local = datetime(target_date.year, target_date.month, target_date.day, hour, minute, tzinfo=tzinfo)
    if day_hint == "today" and target_local <= local_reference:
        return {
            "matched": True,
            "resolved": False,
            "timezoneBasis": tz_name,
            "absoluteTimeIso": "",
            "windowEndAt": "",
            "reason": "requested_time_already_passed_today",
            "clarificationQuestion": "That wall-clock time is already past today. Please say tomorrow if you want the next day instead.",
            "localClockText": target_local.strftime("%Y-%m-%d %H:%M"),
        }
    if not day_hint and target_local <= local_reference:
        return {
            "matched": True,
            "resolved": False,
            "timezoneBasis": tz_name,
            "absoluteTimeIso": "",
            "windowEndAt": "",
            "reason": "past_local_time_requires_explicit_day",
            "clarificationQuestion": "That wall-clock time is already past locally. Please say today or tomorrow explicitly in one sentence.",
            "localClockText": target_local.strftime("%Y-%m-%d %H:%M"),
        }

    target_utc = target_local.astimezone(timezone.utc).replace(microsecond=0)
    window_end = (target_utc + timedelta(minutes=1)).replace(microsecond=0)
    return {
        "matched": True,
        "resolved": True,
        "timezoneBasis": tz_name,
        "absoluteTimeIso": target_utc.isoformat().replace("+00:00", "Z"),
        "windowEndAt": window_end.isoformat().replace("+00:00", "Z"),
        "reason": "",
        "clarificationQuestion": "",
        "localClockText": target_local.strftime("%Y-%m-%d %H:%M"),
    }


def _minutes_from_quantity_and_unit(quantity_token: str, unit_text: str) -> int:
    quantity = parse_small_count_token(quantity_token)
    unit_key = coerce_text(unit_text).lower()
    if quantity <= 0:
        return 0
    if unit_key.startswith(("minute", "min")):
        return quantity
    if unit_key.startswith("hour"):
        return quantity * 60
    if unit_key.startswith("day"):
        return quantity * 24 * 60
    return 0


def parse_explicit_due_window_minutes(prompt: str) -> int:
    lowered = normalize_outbound_prompt(prompt)
    if "within an hour" in lowered or "in an hour" in lowered:
        return 60
    if "within a day" in lowered or "today" in lowered:
        return 24 * 60
    between_window_match = re.search(
        rf"\bin\s+between\s+the\s+({NUMBER_TOKEN_PATTERN}(?:[\s-]+{NUMBER_TOKEN_PATTERN})?)\s*((?:minute|min|hour|day)s?)\s+window\b",
        lowered,
    )
    if between_window_match:
        minutes = _minutes_from_quantity_and_unit(between_window_match.group(1), between_window_match.group(2))
        if minutes > 0:
            return minutes
    shared_patterns = (
        rf"\b(?:within|in|during)\s+(?:the\s+next\s+)?({NUMBER_TOKEN_PATTERN}(?:[\s-]+{NUMBER_TOKEN_PATTERN})?)\s*((?:minute|min|hour|day)s?)\b",
        rf"\b(?:at\s+)?({NUMBER_TOKEN_PATTERN}(?:[\s-]+{NUMBER_TOKEN_PATTERN})?)\s*((?:minute|min|hour|day)s?)\s+distance\s+from\s+(?:now|this\s+(?:one|message))\b",
    )
    for pattern in shared_patterns:
        match = re.search(pattern, lowered)
        if not match:
            continue
        minutes = _minutes_from_quantity_and_unit(match.group(1), match.group(2))
        if minutes > 0:
            return minutes
    next_match = re.search(r"\bnext\s+(\d+)\s*((?:minute|min|hour|day)s?)\b", lowered)
    if next_match:
        minutes = _minutes_from_quantity_and_unit(next_match.group(1), next_match.group(2))
        if minutes > 0:
            return minutes
    return 0


def prompt_references_existing_scheduled_outbound(prompt: str) -> bool:
    lowered = normalize_outbound_prompt(prompt)
    if not any(
        marker in lowered
        for marker in (
            "another message",
            "another check-in",
            "another one",
            "one more message",
            "one more check-in",
            "and another",
            "and one more",
        )
    ):
        return False
    if not any(
        marker in lowered
        for marker in (
            "already scheduled",
            "scheduled one",
            "scheduled message",
            "scheduled check-in",
            "already queued",
            "queued one",
            "already planned",
            "existing scheduled",
        )
    ):
        return False
    return True


def prompt_requests_outbound_contact(prompt: str) -> bool:
    lowered = normalize_outbound_prompt(prompt)
    if prompt_grants_contact_permission(prompt) and not any(
        token in lowered
        for token in (
            "within",
            "send",
            "check on me",
            "check in on me",
            "write to me",
            "text me",
            "message me within",
        )
    ):
        return False
    if prompt_references_existing_scheduled_outbound(prompt):
        return True
    if "send" in lowered and "message" in lowered:
        return True
    return any(
        phrase in lowered
        for phrase in (
            "message me",
            "text me",
            "contact me",
            "check on me",
            "check in on me",
            "write to me",
            "send me",
            "reach out to me",
        )
    )


def normalize_outbound_prompt(prompt: str) -> str:
    lowered = " ".join(coerce_text(prompt).lower().split())
    for old, new in (
        ("winthin", "within"),
        ("witin", "within"),
        ("withing", "within"),
        ("seperate", "separate"),
    ):
        lowered = lowered.replace(old, new)
    return lowered


def compact_outbound_prompt(prompt: str) -> str:
    return " ".join(coerce_text(prompt).split())


def clean_content_directive_text(text: Any) -> str:
    cleaned = normalize_preview(text, 280).strip()
    if not cleaned:
        return ""
    cleaned = cleaned.strip(" \t\r\n\"'`")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def strip_outbound_transport_residue(prompt: str) -> str:
    normalized = coerce_text(prompt).strip()
    if not normalized:
        return ""
    target_sentence_match = re.search(r'TARGET_SENTENCE:\s*"([^"]+)"', normalized, flags=re.IGNORECASE)
    if target_sentence_match:
        extracted = coerce_text(target_sentence_match.group(1))
        if extracted:
            return extracted
    body_match = re.search(r'"body"\s*:\s*"([^"]+)"', normalized, flags=re.IGNORECASE)
    if body_match and re.search(r"replied message|background_context_json", normalized, flags=re.IGNORECASE):
        extracted = coerce_text(body_match.group(1))
        if extracted:
            return extracted
    patterns = (
        r"Conversation info \(untrusted metadata\):\s*```(?:json)?[\s\S]*?```",
        r"Conversation info \(untrusted metadata\):[\s\S]*?(?=Sender \(untrusted metadata\):|Replied message \(untrusted, for context\):|$)",
        r"Sender \(untrusted metadata\):\s*```(?:json)?[\s\S]*?```",
        r"Sender \(untrusted metadata\):[\s\S]*?(?=Replied message \(untrusted, for context\):|$)",
        r"Replied message \(untrusted, for context\):\s*```(?:json)?[\s\S]*?```",
        r"Replied message \(untrusted, for context\):[\s\S]*$",
    )
    stripped = normalized
    for pattern in patterns:
        stripped = re.sub(pattern, "", stripped, flags=re.IGNORECASE)
    stripped = re.sub(r"^\[[^\]]+\]\s*", "", stripped).strip()
    stripped = re.sub(r"\s+", " ", stripped).strip()
    return stripped or normalized


def parse_dispatch_count(prompt: str) -> int:
    lowered = normalize_outbound_prompt(prompt)
    if re.search(r"\b(thrice|three\s+times?|3x|3\s+messages?)\b", lowered):
        return 3
    if re.search(r"\b(three\s+different\s+messages?|3\s+different\s+messages?|three\s+separate\s+messages?|3\s+separate\s+messages?)\b", lowered):
        return 3
    if re.search(r"\b(twice|two\s+times?|2x|two\s+different\s+messages?|2\s+different\s+messages?|two\s+separate\s+messages?|2\s+separate\s+messages?|two\s+messages?|2\s+messages?)\b", lowered):
        return 2
    return 1


def prompt_has_explicit_due_window(
    prompt: str,
    *,
    reference_time_iso: str = "",
    default_timezone: str = DEFAULT_OUTBOUND_TIMEZONE,
) -> bool:
    lowered = normalize_outbound_prompt(prompt)
    if any(token in lowered for token in ("within an hour", "in an hour", "within a day", "today")):
        return True
    if parse_relative_delay_minutes(prompt) > 0:
        return True
    if parse_explicit_due_window_minutes(prompt) > 0:
        return True
    absolute = parse_absolute_clock_request(
        prompt,
        reference_time_iso=reference_time_iso,
        default_timezone=default_timezone,
    )
    if absolute.get("resolved"):
        return True
    return bool(
        re.search(r"(?:within|in)\s+(?:the\s+next\s+)?\d+\s*(?:minute|min|hour|day)s?\b", lowered)
        or re.search(r"\bnext\s+\d+\s*(?:minute|min|hour|day)s?\b", lowered)
    )


def parse_relative_delay_minutes(prompt: str) -> int:
    lowered = normalize_outbound_prompt(prompt)
    receiving_delay_match = re.search(
        rf"\bin\s+({NUMBER_TOKEN_PATTERN}(?:[\s-]+{NUMBER_TOKEN_PATTERN})?)\s*(?:minute|min)s?\s+from\s+(?:you\s+)?receiv(?:e|ing)\s+this\s+message\b",
        lowered,
    )
    if receiving_delay_match:
        parsed = parse_small_count_token(receiving_delay_match.group(1))
        if parsed > 0:
            return parsed
    in_delay_match = re.search(
        rf"\bin\s+({NUMBER_TOKEN_PATTERN}(?:[\s-]+{NUMBER_TOKEN_PATTERN})?)\s*(?:minute|min)s?\b",
        lowered,
    )
    if in_delay_match:
        parsed = parse_small_count_token(in_delay_match.group(1))
        if parsed > 0:
            return parsed
    minute_match = re.search(rf"\bafter\s+({NUMBER_TOKEN_PATTERN}(?:[\s-]+{NUMBER_TOKEN_PATTERN})?)\s*(?:minute|min)s?\b", lowered)
    if minute_match:
        parsed = parse_small_count_token(minute_match.group(1))
        if parsed > 0:
            return parsed
    minute_after_match = re.search(
        rf"\b({NUMBER_TOKEN_PATTERN}(?:[\s-]+{NUMBER_TOKEN_PATTERN})?)\s*(?:minute|min)s?\s+after\s+(?:the\s+)?(?:already\s+scheduled|scheduled|queued|planned|first|previous|prior)\b",
        lowered,
    )
    if minute_after_match:
        parsed = parse_small_count_token(minute_after_match.group(1))
        if parsed > 0:
            return parsed
    minute_after_receiving_match = re.search(
        rf"\b({NUMBER_TOKEN_PATTERN}(?:[\s-]+{NUMBER_TOKEN_PATTERN})?)\s*(?:minute|min)s?\s+after\s+(?:you\s+)?receiv(?:e|ing)\s+(?:this\s+)?message\b",
        lowered,
    )
    if minute_after_receiving_match:
        parsed = parse_small_count_token(minute_after_receiving_match.group(1))
        if parsed > 0:
            return parsed
    minute_from_match = re.search(
        rf"\b({NUMBER_TOKEN_PATTERN}(?:[\s-]+{NUMBER_TOKEN_PATTERN})?)\s*(?:minute|min)s?\s+from\s+(?:now|this\s+(?:one|message)|(?:you\s+)?receiv(?:e|ing)\s+this\s+message)\b",
        lowered,
    )
    if minute_from_match:
        prefix = lowered[: minute_from_match.start()].rstrip()
        if not re.search(r"(?:within|in|next)\s*$", prefix):
            parsed = parse_small_count_token(minute_from_match.group(1))
            if parsed > 0:
                return parsed
    hour_match = re.search(rf"\bafter\s+({NUMBER_TOKEN_PATTERN}(?:[\s-]+{NUMBER_TOKEN_PATTERN})?)\s*hours?\b", lowered)
    if hour_match:
        parsed = parse_small_count_token(hour_match.group(1))
        if parsed > 0:
            return parsed * 60
    hour_after_match = re.search(
        rf"\b({NUMBER_TOKEN_PATTERN}(?:[\s-]+{NUMBER_TOKEN_PATTERN})?)\s*hours?\s+after\s+(?:the\s+)?(?:already\s+scheduled|scheduled|queued|planned|first|previous|prior)\b",
        lowered,
    )
    if hour_after_match:
        parsed = parse_small_count_token(hour_after_match.group(1))
        if parsed > 0:
            return parsed * 60
    hour_from_match = re.search(
        rf"\b({NUMBER_TOKEN_PATTERN}(?:[\s-]+{NUMBER_TOKEN_PATTERN})?)\s*hours?\s+from\s+(?:now|this\s+(?:one|message)|(?:you\s+)?receiv(?:e|ing)\s+this\s+message)\b",
        lowered,
    )
    if hour_from_match:
        prefix = lowered[: hour_from_match.start()].rstrip()
        if not re.search(r"(?:within|in|next)\s*$", prefix):
            parsed = parse_small_count_token(hour_from_match.group(1))
            if parsed > 0:
                return parsed * 60
    return 0


def parse_due_window_minutes(
    prompt: str,
    *,
    reference_time_iso: str = "",
    default_timezone: str = DEFAULT_OUTBOUND_TIMEZONE,
) -> int:
    relative_delay_minutes = parse_relative_delay_minutes(prompt)
    if relative_delay_minutes > 0:
        return relative_delay_minutes
    explicit_window_minutes = parse_explicit_due_window_minutes(prompt)
    if explicit_window_minutes > 0:
        return explicit_window_minutes
    absolute = parse_absolute_clock_request(
        prompt,
        reference_time_iso=reference_time_iso,
        default_timezone=default_timezone,
    )
    if absolute.get("resolved"):
        return 1
    return DEFAULT_FOLLOWUP_WINDOW_MINUTES


def request_spec_from_prompt(
    prompt: str,
    *,
    reference_time_iso: str = "",
    default_timezone: str = DEFAULT_OUTBOUND_TIMEZONE,
    assume_outbound_contact: bool = False,
) -> dict[str, Any]:
    canonical_prompt = strip_outbound_transport_residue(prompt)
    normalized_prompt = normalize_outbound_prompt(canonical_prompt)
    dispatch_count = parse_dispatch_count(canonical_prompt)
    delay_minutes = parse_relative_delay_minutes(canonical_prompt)
    exact_delay = delay_minutes > 0
    absolute_time = parse_absolute_clock_request(
        canonical_prompt,
        reference_time_iso=reference_time_iso,
        default_timezone=default_timezone,
    )
    explicit_window = prompt_has_explicit_due_window(
        canonical_prompt,
        reference_time_iso=reference_time_iso,
        default_timezone=default_timezone,
    )
    window_minutes = parse_due_window_minutes(
        canonical_prompt,
        reference_time_iso=reference_time_iso,
        default_timezone=default_timezone,
    )
    action_kind = "timed_commitment" if explicit_window or dispatch_count > 1 else "bounded_followup"
    return {
        "canonicalPromptText": canonical_prompt,
        "rawTransportPrompt": coerce_text(prompt),
        "normalizedPrompt": normalized_prompt,
        "requestsOutboundContact": bool(assume_outbound_contact or prompt_requests_outbound_contact(canonical_prompt)),
        "dispatchCount": dispatch_count,
        "windowMinutes": window_minutes,
        "delayMinutes": delay_minutes,
        "exactDelay": exact_delay,
        "explicitWindow": explicit_window,
        "actionKind": action_kind,
        "dueTaskContentMode": me_anna_scheduled_due_task_contract.CONTENT_MODE_MAIN_CTL_LIVE_TURN,
        "contentDirectiveClass": "",
        "contentDirectiveText": "",
        "absoluteTimeMatched": bool(absolute_time.get("matched")),
        "absoluteTimeResolved": bool(absolute_time.get("resolved")),
        "absoluteTimeIso": coerce_text(absolute_time.get("absoluteTimeIso")),
        "absoluteWindowEndAt": coerce_text(absolute_time.get("windowEndAt")),
        "absoluteTimeReason": coerce_text(absolute_time.get("reason")),
        "absoluteTimeClarificationQuestion": coerce_text(absolute_time.get("clarificationQuestion")),
        "timezoneBasis": coerce_text(absolute_time.get("timezoneBasis")) or coerce_text(default_timezone) or DEFAULT_OUTBOUND_TIMEZONE,
        "localClockText": coerce_text(absolute_time.get("localClockText")),
    }


def find_session_active_action(
    workspace: pathlib.Path,
    session_key: str,
    *,
    allowed_states: tuple[str, ...] = ("pending", "eligible", "queued", "blocked"),
) -> dict[str, Any]:
    target_session = coerce_text(session_key)
    if not target_session:
        return {}
    state = load_state(workspace)
    actions = [normalize_action_record(item) for item in (state.get("actions") if isinstance(state.get("actions"), list) else []) if isinstance(item, dict)]
    candidates = [
        item
        for item in actions
        if coerce_text(item.get("sessionKey")) == target_session
        and coerce_text(item.get("state")) in set(allowed_states)
    ]
    candidates.sort(key=action_record_sort_key, reverse=True)
    return candidates[0] if candidates else {}


def build_branch_relative_followup_plan(prompt: str, action: dict[str, Any] | None) -> dict[str, Any]:
    current = normalize_action_record(action or {})
    if not current or not coerce_text(current.get("actionId")):
        return {}
    if not prompt_references_existing_scheduled_outbound(prompt):
        return {}
    if coerce_text(current.get("state")) not in {"pending", "eligible", "queued", "blocked"}:
        return {}
    delay_minutes = parse_relative_delay_minutes(prompt)
    if delay_minutes <= 0:
        return {}
    existing_schedule = [normalize_dispatch_slot(item, action_id=coerce_text(current.get("actionId")), index=index) for index, item in enumerate(current.get("dispatchSchedule") if isinstance(current.get("dispatchSchedule"), list) else []) if isinstance(item, dict)]
    if not existing_schedule:
        return {}
    anchor_slot = existing_schedule[-1]
    anchor_start_dt = parse_iso(anchor_slot.get("notBefore")) or parse_iso(current.get("notBefore")) or parse_iso(current.get("dueBy")) or datetime.now(timezone.utc)
    additional_dispatch_count = max(1, int(parse_dispatch_count(prompt) or 1))
    desired_dispatch_count = max(1, int(current.get("desiredDispatchCount") or len(existing_schedule) or 1)) + additional_dispatch_count
    action_kind = "timed_commitment"
    _first_message, followup_message = operator_summary_for_action(action_kind, desired_dispatch_count)
    new_slots: list[dict[str, Any]] = []
    previous_start_dt = anchor_start_dt
    for offset_index in range(additional_dispatch_count):
        slot_not_before_dt = previous_start_dt + timedelta(minutes=delay_minutes)
        slot_due_dt = slot_not_before_dt + timedelta(minutes=1)
        new_slots.append(
            normalize_dispatch_slot(
                {
                    "index": len(existing_schedule) + offset_index,
                    "notBefore": slot_not_before_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
                    "dueBy": slot_due_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
                    "state": "pending" if coerce_text(current.get("permissionState")) == "active" else "blocked",
                    "messageText": "",
                    "messageTextPolicy": "realize_from_main_ctl_at_due_time",
                    "blockedReason": "" if coerce_text(current.get("permissionState")) == "active" else "contact_permission_inactive",
                },
                action_id=coerce_text(current.get("actionId")),
                index=len(existing_schedule) + offset_index,
            )
        )
        previous_start_dt = slot_not_before_dt
    last_slot = new_slots[-1] if new_slots else anchor_slot
    return {
        "targetActionId": coerce_text(current.get("actionId")),
        "anchorSlotId": coerce_text(anchor_slot.get("slotId")),
        "delayMinutes": delay_minutes,
        "additionalDispatchCount": additional_dispatch_count,
        "desiredDispatchCount": desired_dispatch_count,
        "actionKind": action_kind,
        "windowStartAt": coerce_text((new_slots[0] if new_slots else anchor_slot).get("notBefore")),
        "windowEndAt": coerce_text(last_slot.get("dueBy")),
        "newSlots": new_slots,
    }


def analyze_action_alignment(prompt: str, action: dict[str, Any] | None) -> dict[str, Any]:
    normalized_action = normalize_action_record(action or {})
    reference_time_iso = coerce_text(normalized_action.get("createdAt")) or coerce_text(normalized_action.get("notBefore")) or now_iso()
    spec = request_spec_from_prompt(prompt, reference_time_iso=reference_time_iso)
    chained_followup_plan = build_branch_relative_followup_plan(prompt, normalized_action)
    expected_dispatch_count = int(spec["dispatchCount"])
    expected_window_minutes = int(spec["windowMinutes"])
    expected_lane_class = "live_turn"
    if chained_followup_plan:
        expected_dispatch_count = max(1, int(normalized_action.get("desiredDispatchCount") or chained_followup_plan.get("desiredDispatchCount") or expected_dispatch_count))
        followup_window_end = parse_iso(normalized_action.get("dueBy")) or parse_iso(chained_followup_plan.get("windowEndAt"))
        action_start = parse_iso(normalized_action.get("notBefore")) or parse_iso(normalized_action.get("createdAt"))
        if followup_window_end and action_start:
            expected_window_minutes = max(1, int(round((followup_window_end - action_start).total_seconds() / 60.0)))
    expected = {
        "actionKind": spec["actionKind"],
        "dispatchCount": expected_dispatch_count,
        "windowMinutes": expected_window_minutes,
        "laneClass": expected_lane_class,
    }
    actual_window_minutes = 0
    due_dt = parse_iso(normalized_action.get("dueBy"))
    not_before_dt = parse_iso(normalized_action.get("notBefore")) or parse_iso(normalized_action.get("createdAt"))
    if due_dt and not_before_dt:
        actual_window_minutes = max(0, int(round((due_dt - not_before_dt).total_seconds() / 60.0)))
    actual = {
        "actionKind": coerce_text(normalized_action.get("actionKind")),
        "dispatchCount": int(normalized_action.get("desiredDispatchCount") or 1),
        "scheduleCount": len(normalized_action.get("dispatchSchedule") if isinstance(normalized_action.get("dispatchSchedule"), list) else []),
        "windowMinutes": actual_window_minutes,
        "laneClass": coerce_text(normalized_action.get("laneClass")),
    }
    mismatch_reasons: list[str] = []
    if not bool(spec["requestsOutboundContact"]):
        return {"applicable": False, "matches": True, "expected": expected, "actual": actual, "mismatchReasons": mismatch_reasons}
    if actual["actionKind"] != expected["actionKind"]:
        mismatch_reasons.append(f"action_kind:{actual['actionKind']}!={expected['actionKind']}")
    if actual["dispatchCount"] != expected["dispatchCount"]:
        mismatch_reasons.append(f"dispatch_count:{actual['dispatchCount']}!={expected['dispatchCount']}")
    if actual["scheduleCount"] and actual["scheduleCount"] != expected["dispatchCount"]:
        mismatch_reasons.append(f"schedule_count:{actual['scheduleCount']}!={expected['dispatchCount']}")
    if actual["windowMinutes"] and abs(actual["windowMinutes"] - expected["windowMinutes"]) > 2:
        mismatch_reasons.append(f"window_minutes:{actual['windowMinutes']}!={expected['windowMinutes']}")
    if actual["laneClass"] != expected["laneClass"]:
        mismatch_reasons.append(f"lane_class:{actual['laneClass']}!={expected['laneClass']}")
    return {
        "applicable": True,
        "matches": not mismatch_reasons,
        "expected": expected,
        "actual": actual,
        "mismatchReasons": mismatch_reasons,
    }


def rebuild_prompt_derived_action(action: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    current = normalize_action_record(action)
    semantic_prompt = coerce_text(current.get("canonicalPromptText")) or coerce_text(current.get("summary"))
    raw_transport_prompt = coerce_text(current.get("rawTransportPrompt")) or semantic_prompt
    alignment = analyze_action_alignment(semantic_prompt, current)
    if not alignment.get("applicable") or bool(alignment.get("matches")):
        return current, alignment
    anchor = coerce_text(current.get("createdAt")) or coerce_text(current.get("notBefore")) or now_iso()
    spec = request_spec_from_prompt(semantic_prompt, reference_time_iso=anchor)
    live_turn_due_task = True
    lane_class = "live_turn"
    anchor_dt = parse_iso(anchor) or datetime.now(timezone.utc)
    absolute_time_iso = coerce_text(spec.get("absoluteTimeIso"))
    absolute_window_end = coerce_text(spec.get("absoluteWindowEndAt"))
    delay_minutes = max(0, int(spec.get("delayMinutes") or 0))
    exact_delay = bool(spec.get("exactDelay"))
    if absolute_time_iso:
        not_before = absolute_time_iso
        due_by = absolute_window_end or absolute_time_iso
    elif exact_delay and delay_minutes > 0:
        not_before_dt = anchor_dt + timedelta(minutes=delay_minutes)
        due_dt = not_before_dt + timedelta(minutes=1)
        not_before = not_before_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")
        due_by = due_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")
    else:
        not_before = coerce_text(current.get("notBefore")) or anchor
        due_by = (anchor_dt + timedelta(minutes=int(spec["windowMinutes"]))).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    grace_expires_at = ""
    if lane_class in {"thematic", "live_turn"}:
        due_dt_obj = parse_iso(due_by)
        if due_dt_obj is not None:
            grace_expires_at = (due_dt_obj + timedelta(minutes=15)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    first_message, followup_message = operator_summary_for_action(coerce_text(spec["actionKind"]), int(spec["dispatchCount"]))
    repaired = normalize_action_record(
        {
            **current,
            "actionKind": coerce_text(spec["actionKind"]),
            "laneClass": lane_class,
            "canonicalPromptText": coerce_text(spec.get("canonicalPromptText")) or semantic_prompt,
            "rawTransportPrompt": coerce_text(spec.get("rawTransportPrompt")) or raw_transport_prompt,
            "priority": 900 if coerce_text(spec["actionKind"]) == "timed_commitment" else 700,
            "notBefore": not_before,
            "dueBy": due_by,
            "desiredDispatchCount": int(spec["dispatchCount"]),
            "cooldownUntil": due_by if coerce_text(spec["actionKind"]) == "timed_commitment" else "",
            "parallelGroupKey": "|".join(item for item in [coerce_text(current.get("sessionKey")), lane_class] if item),
            "graceExpiresAt": grace_expires_at,
            "dispatchSchedule": build_dispatch_schedule(
                action_id=coerce_text(current.get("actionId")),
                count=int(spec["dispatchCount"]),
                not_before=not_before,
                due_by=due_by,
                first_message=first_message,
                followup_message=followup_message,
                message_text_policy="realize_from_main_ctl_at_due_time",
            ),
            "deferredTaskPacket": build_deferred_task_packet(
                prompt=coerce_text(spec.get("canonicalPromptText")) or semantic_prompt,
                canonical_prompt_text=coerce_text(spec.get("canonicalPromptText")) or semantic_prompt,
                raw_transport_prompt=coerce_text(spec.get("rawTransportPrompt")) or raw_transport_prompt,
                timezone_basis=coerce_text(spec.get("timezoneBasis")) or DEFAULT_OUTBOUND_TIMEZONE,
                source_turn_id=coerce_text(current.get("sourceTurnId")),
                source_directive_id=coerce_text(current.get("sourceDirectiveId")),
                canonical_intent_summary=coerce_text(spec.get("canonicalPromptText")) or semantic_prompt,
                reply_counts_as_dispatch=False,
                lane_class=lane_class,
                supersession_key=coerce_text(current.get("supersessionKey")),
                parallel_group_key="|".join(item for item in [coerce_text(current.get("sessionKey")), lane_class] if item),
                source_surface=coerce_text(current.get("sourceSurface")),
                message_timestamp=coerce_text(current.get("messageTimestamp")),
                origin_class=normalize_origin_class(current.get("originClass"), "operator"),
                visibility_class=normalize_visibility_class(current.get("visibilityClass"), "operator_visible"),
                origin_ref=normalize_origin_ref(current.get("originRef")),
                task_class=DEFERRED_LIVE_TURN_TASK_CLASS,
                executor_key=DEFERRED_LIVE_TURN_EXECUTOR_KEY,
                answer_subject_text=coerce_text(spec.get("canonicalPromptText")) or semantic_prompt,
                task_prompt_mode="fresh_main_ctl_due_turn",
            ),
            "updatedAt": now_iso(),
        }
    )
    return repaired, alignment


def dispatch_spacing_minutes(dispatch_count: int, window_minutes: int) -> int:
    if dispatch_count <= 1:
        return 0
    return max(1, int(window_minutes / max(1, dispatch_count)))


def build_dispatch_schedule(
    *,
    action_id: str,
    count: int,
    not_before: str,
    due_by: str,
    first_message: str,
    followup_message: str,
    message_text_policy: str = "",
) -> list[dict[str, Any]]:
    due_dt = parse_iso(due_by) or datetime.now(timezone.utc)
    start_dt = parse_iso(not_before) or datetime.now(timezone.utc)
    spacing = dispatch_spacing_minutes(count, max(1, int((due_dt - start_dt).total_seconds() / 60.0)))
    out: list[dict[str, Any]] = []
    for idx in range(max(1, count)):
        slot_not_before_dt = start_dt + timedelta(minutes=spacing * idx)
        if slot_not_before_dt > due_dt:
            slot_not_before_dt = due_dt
        out.append(
            normalize_dispatch_slot(
                {
                    "index": idx,
                    "notBefore": slot_not_before_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
                    "dueBy": due_by,
                    "state": "pending",
                    "messageText": "",
                    "messageTextPolicy": message_text_policy,
                },
                action_id=action_id,
                index=idx,
            )
        )
    return out


def title_for_action(action_kind: str) -> str:
    return {
        "long_silence_checkin": "Long-silence ME-ANNA live-turn due",
        "timed_commitment": "Timed ME-ANNA live-turn due",
        "bounded_followup": "Bounded ME-ANNA live-turn due",
    }.get(coerce_text(action_kind), "Outbound action")


def operator_summary_for_action(action_kind: str, dispatch_count: int) -> tuple[str, str]:
    return "", ""


def state_for_actions(actions: list[dict[str, Any]], *, include_synthetic: bool = True) -> dict[str, Any]:
    visible_actions = [
        item
        for item in actions
        if visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=include_synthetic)
    ]
    active = [
        item
        for item in visible_actions
        if coerce_text(item.get("state")) in {"pending", "eligible", "queued", "blocked"}
    ]
    latest = active[0] if active else {}
    return {
        "actions": visible_actions[:160],
        "summary": (
            normalize_preview(f"Outbound action {coerce_text(latest.get('actionId'))} is {coerce_text(latest.get('state'))}: {coerce_text(latest.get('summary'))}", 220)
            if latest
            else "No outbound actions are currently active."
        ),
    }


def upsert_action(
    workspace: pathlib.Path,
    payload: dict[str, Any],
    *,
    supersede_same_kind: bool = False,
) -> dict[str, Any]:
    record = normalize_action_record(payload)
    state = load_state(workspace)
    actions = [normalize_action_record(item) for item in (state.get("actions") if isinstance(state.get("actions"), list) else []) if isinstance(item, dict)]
    if supersede_same_kind:
        for idx, item in enumerate(actions):
            if (
                coerce_text(item.get("sessionKey")) == coerce_text(record.get("sessionKey"))
                and coerce_text(item.get("actionKind")) == coerce_text(record.get("actionKind"))
                and coerce_text(item.get("laneClass")) == coerce_text(record.get("laneClass"))
                and (
                    not coerce_text(record.get("supersessionKey"))
                    or coerce_text(item.get("supersessionKey")) == coerce_text(record.get("supersessionKey"))
                )
                and coerce_text(item.get("state")) in {"pending", "eligible", "queued", "blocked"}
                and normalize_visibility_class(item.get("visibilityClass"), "operator_visible") == normalize_visibility_class(record.get("visibilityClass"), "operator_visible")
            ):
                actions[idx] = normalize_action_record(
                    {
                        **item,
                        "state": "cancelled",
                        "cancelledReason": f"superseded_by:{coerce_text(record.get('actionId'))}",
                        "supersededByActionId": coerce_text(record.get("actionId")),
                        "updatedAt": now_iso(),
                    }
                )
                append_event(
                    workspace,
                    {
                        "eventType": "action_superseded",
                        "actionId": coerce_text(item.get("actionId")),
                        "actionKind": coerce_text(item.get("actionKind")),
                        "state": "cancelled",
                        "summary": f"Outbound action {coerce_text(item.get('actionId'))} was superseded by {coerce_text(record.get('actionId'))}.",
                        "sourceRef": coerce_text(record.get("sourceTurnId")),
                    },
                )
    actions = [item for item in actions if coerce_text(item.get("actionId")) != coerce_text(record.get("actionId"))]
    actions.insert(0, record)
    write_state(workspace, state_for_actions(actions, include_synthetic=True))
    append_event(
        workspace,
        {
            "eventType": "action_opened",
            "actionId": coerce_text(record.get("actionId")),
            "actionKind": coerce_text(record.get("actionKind")),
            "state": coerce_text(record.get("state")),
            "summary": coerce_text(record.get("summary")),
            "sourceRef": coerce_text(record.get("sourceTurnId")),
        },
    )
    return record


def ingest_explicit_request(
    workspace: pathlib.Path,
    *,
    prompt: str,
    session_key: str,
    source_turn_id: str,
    directives_state: dict[str, Any] | None,
    message_timestamp: str = "",
    source_surface: str = "",
    permission_override: bool = False,
    origin_class: str = "operator",
    visibility_class: str = "operator_visible",
    origin_ref: str = "",
) -> dict[str, Any]:
    raw_transport_prompt = coerce_text(prompt)
    canonical_prompt = strip_outbound_transport_residue(prompt)
    if not prompt_requests_outbound_contact(canonical_prompt):
        return {"status": "SKIP", "reason": "no_outbound_request"}
    chained_followup_result = amend_existing_action_with_followup(
        workspace,
        prompt=canonical_prompt,
        session_key=session_key,
        source_turn_id=source_turn_id,
        directives_state=directives_state,
        permission_override=permission_override,
    )
    if chained_followup_result.get("status") == "PASS":
        return chained_followup_result
    active_permission, directive_id = directives_contact_active(directives_state)
    permission_state = "active" if active_permission or permission_override else "missing"
    created_at = now_iso()
    reference_time_iso = coerce_text(message_timestamp) or created_at
    request_spec = request_spec_from_prompt(canonical_prompt, reference_time_iso=reference_time_iso)
    if bool(request_spec.get("absoluteTimeMatched")) and not bool(request_spec.get("absoluteTimeResolved")):
        return {
            "status": "FAIL",
            "reason": coerce_text(request_spec.get("absoluteTimeReason")) or "absolute_time_unresolved",
            "clarificationQuestion": coerce_text(request_spec.get("absoluteTimeClarificationQuestion")),
            "action": {},
        }
    dispatch_count = int(request_spec["dispatchCount"])
    window_minutes = int(request_spec["windowMinutes"])
    delay_minutes = int(request_spec.get("delayMinutes") or 0)
    exact_delay = bool(request_spec.get("exactDelay"))
    action_kind = coerce_text(request_spec["actionKind"])
    scheduled_due_task_contract = me_anna_scheduled_due_task_contract.build_scheduled_due_task_contract(
        content_mode=me_anna_scheduled_due_task_contract.CONTENT_MODE_MAIN_CTL_LIVE_TURN,
        original_prompt_text=canonical_prompt,
        task_prompt_text=canonical_prompt,
        answer_subject_text=canonical_prompt,
        literal_message_text="",
        source_turn_id=source_turn_id,
        source_directive_id=directive_id,
        source_surface=source_surface,
        timezone_basis=coerce_text(request_spec.get("timezoneBasis")) or DEFAULT_OUTBOUND_TIMEZONE,
    )
    live_turn_due_task = True
    lane_class = "live_turn"
    anchor_dt = parse_iso(reference_time_iso) or parse_iso(created_at) or datetime.now(timezone.utc)
    absolute_time_iso = coerce_text(request_spec.get("absoluteTimeIso"))
    absolute_window_end = coerce_text(request_spec.get("absoluteWindowEndAt"))
    if absolute_time_iso:
        not_before = absolute_time_iso
        due_by = absolute_window_end or absolute_time_iso
    elif exact_delay and delay_minutes > 0:
        not_before_dt = anchor_dt + timedelta(minutes=delay_minutes)
        due_dt = not_before_dt + timedelta(minutes=1)
        not_before = not_before_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")
        due_by = due_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")
    else:
        due_dt = anchor_dt + timedelta(minutes=window_minutes)
        not_before = created_at
        due_by = due_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")
    grace_expires_at = ""
    if lane_class in {"thematic", "live_turn"}:
        due_dt_obj = parse_iso(due_by)
        if due_dt_obj is not None:
            grace_expires_at = (due_dt_obj + timedelta(minutes=15)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    first_message, followup_message = operator_summary_for_action(action_kind, dispatch_count)
    provisional = normalize_action_record(
        {
            "actionKind": action_kind,
            "laneClass": lane_class,
            "supersessionKey": "",
            "parallelGroupKey": "|".join(item for item in [session_key, lane_class] if item),
            "sessionKey": session_key,
            "sourceDirectiveId": directive_id,
            "sourceTurnId": source_turn_id,
            "canonicalPromptText": canonical_prompt,
            "rawTransportPrompt": raw_transport_prompt,
            "sourceSurface": coerce_text(source_surface),
            "messageTimestamp": coerce_text(message_timestamp),
            "channel": TELEGRAM_CHANNEL,
            "permissionState": permission_state,
            "reviewRequirementClass": "none" if permission_state == "active" else "permission_required",
            "priority": 900 if action_kind == "timed_commitment" else 700,
            "notBefore": not_before,
            "dueBy": due_by,
            "desiredDispatchCount": dispatch_count,
            "cooldownUntil": due_by if action_kind == "timed_commitment" else "",
            "state": "pending" if permission_state == "active" else "blocked",
            "blockedReason": "" if permission_state == "active" else "contact_permission_inactive",
            "summary": normalize_preview(canonical_prompt, 220),
            "sourceKind": "operator_prompt",
            "originClass": normalize_origin_class(origin_class, "operator"),
            "visibilityClass": normalize_visibility_class(visibility_class, "operator_visible"),
            "originRef": normalize_origin_ref(origin_ref),
            "preparationState": "none",
            "graceExpiresAt": grace_expires_at,
            "deferredTaskPacket": build_deferred_task_packet(
                prompt=canonical_prompt,
                canonical_prompt_text=canonical_prompt,
                raw_transport_prompt=raw_transport_prompt,
                timezone_basis=coerce_text(request_spec.get("timezoneBasis")) or DEFAULT_OUTBOUND_TIMEZONE,
                source_turn_id=source_turn_id,
                source_directive_id=directive_id,
                canonical_intent_summary=normalize_preview(canonical_prompt, 220),
                reply_counts_as_dispatch=False,
                lane_class=lane_class,
                supersession_key="",
                parallel_group_key="|".join(item for item in [session_key, lane_class] if item),
                source_surface=source_surface,
                message_timestamp=message_timestamp,
                origin_class=origin_class,
                visibility_class=visibility_class,
                origin_ref=origin_ref,
                task_class=DEFERRED_LIVE_TURN_TASK_CLASS,
                executor_key=DEFERRED_LIVE_TURN_EXECUTOR_KEY,
                answer_subject_text=canonical_prompt,
                literal_message_text="",
                scheduled_due_task_contract=scheduled_due_task_contract,
                task_prompt_mode="fresh_main_ctl_due_turn",
            ),
        }
    )
    record = upsert_action(
        workspace,
        {
            **provisional,
            "dispatchSchedule": build_dispatch_schedule(
                action_id=coerce_text(provisional.get("actionId")),
                count=dispatch_count,
                not_before=not_before,
                due_by=due_by,
                first_message=first_message,
                followup_message=followup_message,
                message_text_policy="realize_from_main_ctl_at_due_time",
            ),
        },
        supersede_same_kind=False,
    )
    packet = record.get("deferredTaskPacket") if isinstance(record.get("deferredTaskPacket"), dict) else {}
    if coerce_text(packet.get("packetId")):
        try:
            import me_anna_spacetime_journal as spacetime_journal

            spacetime_journal.append_spacetime_event(
                workspace,
                {
                    "stream": "deferred_task",
                    "event_type": "deferred_task_packet_created",
                    "occurred_at": created_at,
                    "recorded_at": now_iso(),
                    "lane": "main_lane",
                    "organ_key": "main_lane",
                    "session_key": coerce_text(record.get("sessionKey")),
                    "turn_id": coerce_text(record.get("sourceTurnId")),
                    "action_id": coerce_text(record.get("actionId")),
                    "source_ref": coerce_text(record.get("sourceTurnId")) or "ingest_explicit_request",
                    "summary": normalize_preview(
                        f"Deferred task packet {coerce_text(packet.get('packetId'))} was created for {coerce_text(record.get('actionId'))}.",
                        220,
                    ),
                    "payload_json": {
                        "packet": packet,
                        "actionId": coerce_text(record.get("actionId")),
                        "sessionKey": coerce_text(record.get("sessionKey")),
                        "sourceTurnId": coerce_text(record.get("sourceTurnId")),
                    },
                },
            )
        except Exception:
            pass
    return {"status": "PASS", "reason": coerce_text(record.get("summary")), "action": record}


def amend_existing_action_with_followup(
    workspace: pathlib.Path,
    *,
    prompt: str,
    session_key: str,
    source_turn_id: str,
    directives_state: dict[str, Any] | None,
    permission_override: bool = False,
    target_action_id: str = "",
) -> dict[str, Any]:
    requested_target = normalize_action_ref(target_action_id)
    active_permission, directive_id = directives_contact_active(directives_state)
    permission_state = "active" if active_permission or permission_override else "missing"
    target_action = find_session_active_action(workspace, session_key)
    if requested_target and normalize_action_ref(target_action.get("actionId")) != requested_target:
        state = load_state(workspace)
        actions = [normalize_action_record(item) for item in (state.get("actions") if isinstance(state.get("actions"), list) else []) if isinstance(item, dict)]
        target_action = next(
            (
                item
                for item in actions
                if normalize_action_ref(item.get("actionId")) == requested_target
                and coerce_text(item.get("sessionKey")) == coerce_text(session_key)
                and coerce_text(item.get("state")) in {"pending", "eligible", "queued", "blocked"}
            ),
            {},
        )
    followup_plan = build_branch_relative_followup_plan(prompt, target_action)
    if not followup_plan:
        return {"status": "SKIP", "reason": "no_existing_scheduled_followup_target", "action": {}}
    target_id = coerce_text(followup_plan.get("targetActionId"))

    def mutate(action: dict[str, Any]) -> dict[str, Any]:
        current = normalize_action_record(action)
        if normalize_action_ref(current.get("actionId")) != normalize_action_ref(target_id):
            return current
        schedule = [
            normalize_dispatch_slot(item, action_id=target_id, index=index)
            for index, item in enumerate(current.get("dispatchSchedule") if isinstance(current.get("dispatchSchedule"), list) else [])
            if isinstance(item, dict)
        ]
        base_index = len(schedule)
        schedule.extend(
            normalize_dispatch_slot(item, action_id=target_id, index=base_index + index)
            for index, item in enumerate(followup_plan.get("newSlots") if isinstance(followup_plan.get("newSlots"), list) else [])
            if isinstance(item, dict)
        )
        return normalize_action_record(
            {
                **current,
                "actionKind": coerce_text(followup_plan.get("actionKind")) or coerce_text(current.get("actionKind")),
                "sourceDirectiveId": coerce_text(current.get("sourceDirectiveId")) or directive_id,
                "permissionState": permission_state,
                "reviewRequirementClass": "none" if permission_state == "active" else "permission_required",
                "desiredDispatchCount": max(1, int(followup_plan.get("desiredDispatchCount") or current.get("desiredDispatchCount") or 1)),
                "dueBy": coerce_text(followup_plan.get("windowEndAt")) or coerce_text(current.get("dueBy")),
                "cooldownUntil": coerce_text(followup_plan.get("windowEndAt")) or coerce_text(current.get("cooldownUntil")),
                "state": "blocked" if permission_state != "active" else coerce_text(current.get("state")) or "pending",
                "blockedReason": "" if permission_state == "active" else "contact_permission_inactive",
                "dispatchSchedule": schedule,
                "updatedAt": now_iso(),
            }
        )

    updated = _update_action_slot(workspace, target_id, mutate)
    if not updated:
        return {"status": "SKIP", "reason": "existing_action_update_failed", "action": {}}
    append_event(
        workspace,
        {
            "eventType": "action_amended",
            "actionId": target_id,
            "actionKind": coerce_text(updated.get("actionKind")),
            "state": coerce_text(updated.get("state")),
            "summary": normalize_preview(
                f"Outbound action {target_id} appended {int(followup_plan.get('additionalDispatchCount') or 0)} chained follow-up dispatch(es) {int(followup_plan.get('delayMinutes') or 0)} minute(s) after {coerce_text(followup_plan.get('anchorSlotId'))}.",
                220,
            ),
            "sourceRef": source_turn_id,
        },
    )
    return {
        "status": "PASS",
        "reason": "existing_outbound_action_amended",
        "action": updated,
        "amendment": followup_plan,
    }


def migrate_long_silence_checkin(
    workspace: pathlib.Path,
    reciprocity_state: dict[str, Any] | None,
    directives_state: dict[str, Any] | None,
) -> dict[str, Any]:
    reciprocity = reciprocity_state if isinstance(reciprocity_state, dict) else {}
    queued = reciprocity.get("queuedCheckinCandidate") if isinstance(reciprocity.get("queuedCheckinCandidate"), dict) else {}
    if coerce_text(queued.get("questionKey")) != "operator-long-silence-checkin":
        return {"status": "SKIP", "reason": "no_long_silence_candidate"}
    state = load_state(workspace)
    actions = [normalize_action_record(item) for item in (state.get("actions") if isinstance(state.get("actions"), list) else []) if isinstance(item, dict)]
    if any(coerce_text(item.get("actionKind")) == "long_silence_checkin" and coerce_text(item.get("state")) in {"pending", "eligible", "queued", "blocked"} for item in actions):
        return {"status": "SKIP", "reason": "long_silence_already_migrated"}
    active_permission, directive_id = directives_contact_active(directives_state)
    permission_state = "active" if active_permission else "missing"
    first_message, followup_message = operator_summary_for_action("long_silence_checkin", 1)
    not_before = coerce_text(queued.get("nextEligibleAt")) or coerce_text(queued.get("openedAt")) or now_iso()
    anchor_dt = parse_iso(not_before) or datetime.now(timezone.utc)
    due_by = (anchor_dt + timedelta(minutes=DEFAULT_FOLLOWUP_WINDOW_MINUTES)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    provisional = normalize_action_record(
        {
            "actionKind": "long_silence_checkin",
            "laneClass": "live_turn",
            "sessionKey": "agent:main:heartbeat-monitor",
            "sourceDirectiveId": directive_id,
            "channel": TELEGRAM_CHANNEL,
            "permissionState": permission_state,
            "reviewRequirementClass": "none" if permission_state == "active" else "permission_required",
            "priority": 300,
            "notBefore": not_before,
            "dueBy": due_by,
            "desiredDispatchCount": 1,
            "state": "pending" if permission_state == "active" else "blocked",
            "blockedReason": "" if permission_state == "active" else "contact_permission_inactive",
            "summary": coerce_text(queued.get("summary")) or "Operator silence is prolonged; a bounded check-in is queued.",
            "sourceKind": "reciprocity_migration",
            "originClass": "system",
            "visibilityClass": "internal_only",
            "originRef": coerce_text(queued.get("deliveryQueueId")) or "long_silence_checkin_migration",
            "deferredTaskPacket": build_deferred_task_packet(
                prompt=coerce_text(queued.get("summary")) or "Run a bounded long-silence check-in from current controller truth.",
                canonical_prompt_text=coerce_text(queued.get("summary")) or "Run a bounded long-silence check-in from current controller truth.",
                raw_transport_prompt=coerce_text(queued.get("summary")) or "",
                timezone_basis=DEFAULT_OUTBOUND_TIMEZONE,
                source_turn_id="",
                source_directive_id=directive_id,
                canonical_intent_summary=coerce_text(queued.get("summary")) or "Operator silence is prolonged; a bounded check-in is due.",
                reply_counts_as_dispatch=False,
                lane_class="live_turn",
                supersession_key="",
                parallel_group_key="agent:main:heartbeat-monitor|live_turn",
                source_surface="system",
                message_timestamp=not_before,
                origin_class="system",
                visibility_class="internal_only",
                origin_ref=coerce_text(queued.get("deliveryQueueId")) or "long_silence_checkin_migration",
                task_class=DEFERRED_LIVE_TURN_TASK_CLASS,
                executor_key=DEFERRED_LIVE_TURN_EXECUTOR_KEY,
                answer_subject_text=coerce_text(queued.get("summary")) or "Run a bounded long-silence check-in from current controller truth.",
                task_prompt_mode="fresh_main_ctl_due_turn",
            ),
        }
    )
    record = upsert_action(
        workspace,
        {
            **provisional,
            "dispatchSchedule": build_dispatch_schedule(
                action_id=coerce_text(provisional.get("actionId")),
                count=1,
                not_before=coerce_text(provisional.get("notBefore")),
                due_by=coerce_text(provisional.get("dueBy")),
                first_message=first_message,
                followup_message=followup_message,
                message_text_policy="realize_from_main_ctl_at_due_time",
            ),
        },
        supersede_same_kind=False,
    )
    append_event(
        workspace,
        {
            "eventType": "action_migrated",
            "actionId": coerce_text(record.get("actionId")),
            "actionKind": "long_silence_checkin",
            "state": coerce_text(record.get("state")),
            "summary": "Migrated long-silence check-in from reciprocity queued-review state into controller outbound action state.",
            "sourceRef": coerce_text(queued.get("deliveryQueueId")) or coerce_text(queued.get("questionKey")),
        },
    )
    return {"status": "PASS", "action": record}


def reconcile(
    workspace: pathlib.Path,
    *,
    directives_state: dict[str, Any] | None,
    reciprocity_state: dict[str, Any] | None,
    source_ref: str = "",
) -> dict[str, Any]:
    migrated = migrate_long_silence_checkin(workspace, reciprocity_state, directives_state)
    active_permission, directive_id = directives_contact_active(directives_state)
    permission_state = "active" if active_permission else "missing"
    state = load_state(workspace)
    actions = [normalize_action_record(item) for item in (state.get("actions") if isinstance(state.get("actions"), list) else []) if isinstance(item, dict)]
    now_dt = datetime.now(timezone.utc)
    eligible: list[dict[str, Any]] = []
    blocked: list[dict[str, Any]] = []
    expired: list[dict[str, Any]] = []
    updated_actions: list[dict[str, Any]] = []
    for action in actions:
        current = normalize_action_record({**action})
        if not visible_in_normal_surfaces(current.get("originClass"), current.get("visibilityClass"), include_synthetic=False):
            updated_actions.append(current)
            continue
        if coerce_text(current.get("state")) in {"sent", "cancelled", "failed", "expired"}:
            updated_actions.append(current)
            continue
        if coerce_text(current.get("sourceKind")) == "operator_prompt" and coerce_text(current.get("state")) in {"pending", "eligible", "blocked"}:
            current, repair_alignment = rebuild_prompt_derived_action(current)
            if repair_alignment.get("applicable") and not repair_alignment.get("matches"):
                append_event(
                    workspace,
                    {
                        "eventType": "action_repaired_from_prompt",
                        "actionId": coerce_text(current.get("actionId")),
                        "actionKind": coerce_text(current.get("actionKind")),
                        "state": coerce_text(current.get("state")),
                        "summary": normalize_preview(
                            f"Repaired outbound action {coerce_text(current.get('actionId'))} from prompt-derived intent: {'; '.join(repair_alignment.get('mismatchReasons') or [])}.",
                            220,
                        ),
                        "sourceRef": coerce_text(current.get("sourceTurnId")) or source_ref,
                    },
                )
        current["permissionState"] = permission_state
        current["sourceDirectiveId"] = coerce_text(current.get("sourceDirectiveId")) or directive_id
        if permission_state != "active":
            current["state"] = "cancelled" if coerce_text(current.get("state")) == "queued" else "blocked"
            current["blockedReason"] = "contact_permission_inactive"
            current["updatedAt"] = now_iso()
            blocked.append(current)
            updated_actions.append(current)
            continue
        slots = []
        for idx, slot in enumerate(current.get("dispatchSchedule") if isinstance(current.get("dispatchSchedule"), list) else []):
            normalized_slot = normalize_dispatch_slot(slot, action_id=coerce_text(current.get("actionId")), index=idx)
            slot_not_before = parse_iso(normalized_slot.get("notBefore"))
            if slot_review_pending(normalized_slot):
                if action_review_grace_active(current, current_time=now_dt):
                    blocked.append({**current, "dispatchSchedule": [normalized_slot]})
                    slots.append(normalized_slot)
                    continue
                normalized_slot["state"] = "failed"
                normalized_slot["failureClass"] = "review_preparation_timeout"
                normalized_slot["blockedReason"] = "review_preparation_timeout"
                blocked.append({**current, "dispatchSchedule": [normalized_slot]})
            if coerce_text(normalized_slot.get("state")) in {"pending", "eligible", "blocked"}:
                if slot_not_before and now_dt >= slot_not_before.astimezone(timezone.utc):
                    normalized_slot = apply_slot_lateness_metadata(normalized_slot, current_time=now_dt)
                    normalized_slot["state"] = "eligible"
                    normalized_slot["failureClass"] = ""
                    normalized_slot["blockedReason"] = ""
                    eligible.append({**current, "dispatchSchedule": [normalized_slot]})
                elif not slot_not_before:
                    normalized_slot = apply_slot_lateness_metadata(normalized_slot, current_time=now_dt)
                    normalized_slot["state"] = "eligible"
                    normalized_slot["failureClass"] = ""
                    normalized_slot["blockedReason"] = ""
                    eligible.append({**current, "dispatchSchedule": [normalized_slot]})
            slots.append(normalized_slot)
        current["dispatchSchedule"] = slots
        aggregate = derive_action_aggregate(current, slots)
        current["completedDispatchCount"] = int(aggregate.get("completedDispatchCount") or 0)
        current["lastOperatorMessageId"] = coerce_text(aggregate.get("lastOperatorMessageId")) or current.get("lastOperatorMessageId")
        current["deliveryQueueId"] = coerce_text(aggregate.get("deliveryQueueId")) or current.get("deliveryQueueId")
        current["proofPath"] = coerce_text(aggregate.get("proofPath")) or current.get("proofPath")
        current["blockedReason"] = coerce_text(aggregate.get("blockedReason")) or current.get("blockedReason")
        current["state"] = coerce_text(aggregate.get("state")) or current.get("state")
        current["updatedAt"] = now_iso()
        updated_actions.append(current)
        write_state(workspace, state_for_actions(updated_actions, include_synthetic=True))
    return {
        "status": "PASS",
        "reason": normalize_preview(f"Outbound action reconcile found {len(eligible)} eligible, {len(blocked)} blocked, and {len(expired)} expired action(s).", 220),
        "migratedAction": migrated.get("action") if isinstance(migrated.get("action"), dict) else {},
        "eligibleActions": eligible[:8],
        "blockedActions": blocked[:8],
        "expiredActions": expired[:8],
        "outboundActionState": load_state(workspace),
    }


def _update_action_slot(workspace: pathlib.Path, action_id: str, mutator) -> dict[str, Any]:
    state = load_state(workspace)
    actions = [normalize_action_record(item) for item in (state.get("actions") if isinstance(state.get("actions"), list) else []) if isinstance(item, dict)]
    updated_action: dict[str, Any] = {}
    for idx, action in enumerate(actions):
        if coerce_text(action.get("actionId")) != action_id:
            continue
        updated_action = normalize_action_record(mutator(action))
        actions[idx] = updated_action
        break
    if updated_action:
        write_state(workspace, state_for_actions(actions, include_synthetic=True))
    return updated_action


def mark_action_queued(
    workspace: pathlib.Path,
    *,
    action_id: str,
    operator_message_id: str,
    delivery_queue_id: str,
    message_text: str = "",
    source_ref: str = "",
) -> dict[str, Any]:
    queued_message_text = coerce_text(message_text)

    def mutate(action: dict[str, Any]) -> dict[str, Any]:
        action = normalize_action_record(action)
        for idx, slot in enumerate(action.get("dispatchSchedule") if isinstance(action.get("dispatchSchedule"), list) else []):
            normalized_slot = normalize_dispatch_slot(slot, action_id=action_id, index=idx)
            if coerce_text(normalized_slot.get("state")) not in {"eligible", "pending"} and not slot_review_pending(normalized_slot):
                continue
            normalized_slot["state"] = "queued"
            normalized_slot["operatorMessageId"] = operator_message_id
            normalized_slot["deliveryQueueId"] = delivery_queue_id
            attempted_at = now_iso()
            normalized_slot["attemptedAt"] = attempted_at
            normalized_slot = apply_slot_lateness_metadata(
                normalized_slot,
                current_time=parse_iso(attempted_at) or datetime.now(timezone.utc),
            )
            normalized_slot["blockedReason"] = ""
            normalized_slot["failureClass"] = ""
            if queued_message_text:
                normalized_slot["messageText"] = normalize_preview(queued_message_text, 220)
            proof_rel = write_proof(
                workspace,
                action,
                normalized_slot,
                {
                    "attemptedAt": normalized_slot["attemptedAt"],
                    "operatorMessageId": operator_message_id,
                    "deliveryQueueId": delivery_queue_id,
                    "deliveryStatus": "queued_operator_message",
                    "messageText": normalized_slot.get("messageText"),
                    "late": normalized_slot.get("late"),
                    "lateBySeconds": normalized_slot.get("lateBySeconds"),
                    "dueWindowMissed": normalized_slot.get("dueWindowMissed"),
                    "deliveryTimingClass": normalized_slot.get("deliveryTimingClass"),
                    "summary": f"Outbound action {action_id} queued operator message {operator_message_id}.",
                },
            )
            normalized_slot["proofPath"] = proof_rel
            action["dispatchSchedule"][idx] = normalized_slot
            action["proofPath"] = proof_rel
            action["lastOperatorMessageId"] = operator_message_id
            action["deliveryQueueId"] = delivery_queue_id
            action["state"] = "queued"
            action["updatedAt"] = now_iso()
            break
        return action

    updated = _update_action_slot(workspace, action_id, mutate)
    if updated:
        append_event(workspace, {"eventType": "action_queued", "actionId": action_id, "actionKind": coerce_text(updated.get("actionKind")), "state": "queued", "summary": f"Outbound action {action_id} was queued into operator_messages.", "sourceRef": source_ref})
    return updated


def mark_action_review_pending(
    workspace: pathlib.Path,
    *,
    action_id: str,
    slot_id: str,
    delivery_queue_id: str,
    review_state: str,
    source_ref: str = "",
) -> dict[str, Any]:
    normalized_slot_id = coerce_text(slot_id)
    normalized_queue_id = coerce_text(delivery_queue_id)
    normalized_review_state = coerce_text(review_state).lower()
    blocked_reason = "pending_main_review" if normalized_review_state == "pending_main" else "pending_backvoice_review"

    def mutate(action: dict[str, Any]) -> dict[str, Any]:
        current = normalize_action_record(action)
        for idx, slot in enumerate(current.get("dispatchSchedule") if isinstance(current.get("dispatchSchedule"), list) else []):
            normalized_slot = normalize_dispatch_slot(slot, action_id=action_id, index=idx)
            if coerce_text(normalized_slot.get("slotId")) != normalized_slot_id:
                continue
            if coerce_text(normalized_slot.get("state")) in {"sent", "cancelled", "expired", "failed"}:
                return current
            normalized_slot["state"] = "blocked"
            normalized_slot["deliveryQueueId"] = normalized_queue_id or coerce_text(normalized_slot.get("deliveryQueueId"))
            normalized_slot["attemptedAt"] = coerce_text(normalized_slot.get("attemptedAt")) or now_iso()
            normalized_slot["blockedReason"] = blocked_reason
            normalized_slot["failureClass"] = ""
            current["dispatchSchedule"][idx] = normalized_slot
            break
        current["preparationState"] = normalized_review_state or current.get("preparationState") or "none"
        aggregate = derive_action_aggregate(
            current,
            [item for item in current.get("dispatchSchedule") if isinstance(item, dict)],
        )
        current["completedDispatchCount"] = int(aggregate.get("completedDispatchCount") or 0)
        current["deliveryQueueId"] = coerce_text(aggregate.get("deliveryQueueId")) or current.get("deliveryQueueId")
        current["blockedReason"] = coerce_text(aggregate.get("blockedReason")) or blocked_reason
        current["state"] = coerce_text(aggregate.get("state")) or "blocked"
        current["updatedAt"] = now_iso()
        return current

    updated = _update_action_slot(workspace, action_id, mutate)
    if updated:
        append_event(
            workspace,
            {
                "eventType": "action_review_pending",
                "actionId": action_id,
                "actionKind": coerce_text(updated.get("actionKind")),
                "state": coerce_text(updated.get("state")),
                "summary": f"Outbound action {action_id} is waiting on {blocked_reason}.",
                "sourceRef": source_ref,
            },
        )
    return updated


def mark_action_prepared(
    workspace: pathlib.Path,
    *,
    action_id: str,
    slot_id: str,
    prepared_title: str,
    prepared_message: str,
    prepared_why_now: str,
    prepared_bounded_next_action: str,
    prepared_backvoice_review_id: str = "",
    prepared_main_review_id: str = "",
    source_ref: str = "",
) -> dict[str, Any]:
    normalized_slot_id = coerce_text(slot_id)

    def mutate(action: dict[str, Any]) -> dict[str, Any]:
        current = normalize_action_record(action)
        if coerce_text(current.get("laneClass")) != "thematic":
            return current
        current["preparationState"] = "ready"
        current["preparedTitle"] = normalize_preview(prepared_title, 220)
        current["preparedMessage"] = normalize_preview(prepared_message, 400)
        current["preparedWhyNow"] = normalize_preview(prepared_why_now, 220)
        current["preparedBoundedNextAction"] = normalize_preview(prepared_bounded_next_action, 220)
        current["preparedBackvoiceReviewId"] = coerce_text(prepared_backvoice_review_id)
        current["preparedMainReviewId"] = coerce_text(prepared_main_review_id)
        current["preparedAt"] = now_iso()
        for idx, slot in enumerate(current.get("dispatchSchedule") if isinstance(current.get("dispatchSchedule"), list) else []):
            normalized_slot = normalize_dispatch_slot(slot, action_id=action_id, index=idx)
            if coerce_text(normalized_slot.get("slotId")) != normalized_slot_id:
                continue
            if coerce_text(normalized_slot.get("state")) == "blocked" and coerce_text(normalized_slot.get("blockedReason")) in REVIEW_PENDING_BLOCKED_REASONS:
                normalized_slot["blockedReason"] = ""
                normalized_slot["failureClass"] = ""
                normalized_slot["state"] = "pending"
                current["dispatchSchedule"][idx] = normalized_slot
            break
        current["updatedAt"] = now_iso()
        return current

    updated = _update_action_slot(workspace, action_id, mutate)
    if updated:
        append_event(
            workspace,
            {
                "eventType": "action_prepared",
                "actionId": action_id,
                "actionKind": coerce_text(updated.get("actionKind")),
                "state": coerce_text(updated.get("state")),
                "summary": f"Outbound action {action_id} thematic preparation is ready.",
                "sourceRef": source_ref,
            },
        )
    return updated


def mark_action_delivery_result(
    workspace: pathlib.Path,
    *,
    action_id: str,
    operator_message_id: str,
    delivery_status: str,
    sent_at: str = "",
    telegram_message_id: str = "",
    delivery_message_id: str = "",
    delivery_receipt_at: str = "",
    blocked_reason: str = "",
    failure_class: str = "",
    source_ref: str = "",
) -> dict[str, Any]:
    delivery_key = coerce_text(delivery_status).lower()

    def mutate(action: dict[str, Any]) -> dict[str, Any]:
        action = normalize_action_record(action)
        for idx, slot in enumerate(action.get("dispatchSchedule") if isinstance(action.get("dispatchSchedule"), list) else []):
            normalized_slot = normalize_dispatch_slot(slot, action_id=action_id, index=idx)
            if coerce_text(normalized_slot.get("operatorMessageId")) != operator_message_id:
                continue
            event_time = parse_iso(sent_at) or datetime.now(timezone.utc)
            if delivery_key == "sent":
                normalized_slot["state"] = "sent"
                normalized_slot["sentAt"] = sent_at or now_iso()
                event_time = parse_iso(normalized_slot.get("sentAt")) or event_time
            elif delivery_key in {"suppressed_expired", "expired_unsent"}:
                normalized_slot["state"] = "expired"
                normalized_slot["blockedReason"] = blocked_reason or "due_window_elapsed"
                normalized_slot["failureClass"] = failure_class or "due_window_elapsed"
            elif delivery_key in {"suppressed", "already_sent"}:
                normalized_slot["state"] = "cancelled"
                normalized_slot["blockedReason"] = blocked_reason or delivery_key
            elif delivery_key in {"blocked", "deferred"}:
                normalized_slot["state"] = "blocked"
                normalized_slot["blockedReason"] = blocked_reason or delivery_key
                normalized_slot["failureClass"] = failure_class or delivery_key
            else:
                normalized_slot["state"] = "failed"
                normalized_slot["blockedReason"] = blocked_reason or delivery_key or "delivery_failed"
                normalized_slot["failureClass"] = failure_class or delivery_key or "delivery_failed"
            normalized_slot = apply_slot_lateness_metadata(normalized_slot, current_time=event_time)
            proof_rel = write_proof(
                workspace,
                action,
                normalized_slot,
                {
                    "attemptedAt": normalized_slot.get("attemptedAt") or now_iso(),
                    "operatorMessageId": operator_message_id,
                    "deliveryQueueId": normalized_slot.get("deliveryQueueId"),
                    "deliveryStatus": delivery_key,
                    "sentAt": normalized_slot.get("sentAt"),
                    "telegramMessageId": telegram_message_id,
                    "deliveryMessageId": delivery_message_id or telegram_message_id,
                    "deliveryReceiptAt": delivery_receipt_at or normalized_slot.get("sentAt"),
                    "blockedReason": normalized_slot.get("blockedReason"),
                    "failureClass": normalized_slot.get("failureClass"),
                    "late": normalized_slot.get("late"),
                    "lateBySeconds": normalized_slot.get("lateBySeconds"),
                    "dueWindowMissed": normalized_slot.get("dueWindowMissed"),
                    "deliveryTimingClass": normalized_slot.get("deliveryTimingClass"),
                    "summary": f"Outbound action {action_id} delivery {delivery_key}.",
                },
            )
            normalized_slot["proofPath"] = proof_rel
            action["dispatchSchedule"][idx] = normalized_slot
            action["proofPath"] = proof_rel
            action["lastOperatorMessageId"] = operator_message_id
            break
        aggregate = derive_action_aggregate(
            action,
            [item for item in action.get("dispatchSchedule") if isinstance(item, dict)],
        )
        action["completedDispatchCount"] = int(aggregate.get("completedDispatchCount") or 0)
        action["lastOperatorMessageId"] = coerce_text(aggregate.get("lastOperatorMessageId")) or action.get("lastOperatorMessageId")
        action["deliveryQueueId"] = coerce_text(aggregate.get("deliveryQueueId")) or action.get("deliveryQueueId")
        action["proofPath"] = coerce_text(aggregate.get("proofPath")) or action.get("proofPath")
        action["blockedReason"] = coerce_text(aggregate.get("blockedReason")) or action.get("blockedReason")
        action["state"] = coerce_text(aggregate.get("state")) or action.get("state")
        if coerce_text(action.get("state")) == "cancelled":
            action["cancelledReason"] = blocked_reason or delivery_key
        action["updatedAt"] = now_iso()
        return action

    updated = _update_action_slot(workspace, action_id, mutate)
    if updated:
        append_event(workspace, {"eventType": f"action_{delivery_key or 'updated'}", "actionId": action_id, "actionKind": coerce_text(updated.get("actionKind")), "state": coerce_text(updated.get("state")), "summary": f"Outbound action {action_id} delivery result: {delivery_key or 'updated'}.", "sourceRef": source_ref})
    return updated


def mark_action_deferred_task_realized(
    workspace: pathlib.Path,
    *,
    action_id: str,
    realization_status: str,
    realized_at: str = "",
) -> dict[str, Any]:
    def mutate(action: dict[str, Any]) -> dict[str, Any]:
        current = normalize_action_record(action)
        packet = deferred_task_packet_for_action(current)
        if not packet:
            return current
        packet["lastRealizationAt"] = coerce_text(realized_at) or now_iso()
        packet["lastRealizationStatus"] = coerce_text(realization_status)
        current["deferredTaskPacket"] = normalize_deferred_task_packet(packet)
        current["updatedAt"] = now_iso()
        return current

    updated = _update_action_slot(workspace, action_id, mutate)
    if updated:
        packet = updated.get("deferredTaskPacket") if isinstance(updated.get("deferredTaskPacket"), dict) else {}
        try:
            import me_anna_spacetime_journal as spacetime_journal

            spacetime_journal.append_spacetime_event(
                workspace,
                {
                    "stream": "deferred_task",
                    "event_type": "deferred_task_realized",
                    "occurred_at": coerce_text(realized_at) or now_iso(),
                    "recorded_at": now_iso(),
                    "lane": "main_lane",
                    "organ_key": "main_lane",
                    "session_key": coerce_text(updated.get("sessionKey")),
                    "turn_id": coerce_text(updated.get("sourceTurnId")),
                    "action_id": action_id,
                    "source_ref": action_id,
                    "summary": normalize_preview(
                        f"Deferred task packet {coerce_text(packet.get('packetId'))} realized for {action_id}.",
                        220,
                    ),
                    "payload_json": {
                        "packet": packet,
                        "realizationStatus": coerce_text(realization_status),
                    },
                },
            )
        except Exception:
            pass
    return updated


def mark_action_due_task_realization_failed(
    workspace: pathlib.Path,
    *,
    action_id: str,
    slot_id: str,
    blocked_reason: str,
    failure_class: str,
    source_ref: str = "",
) -> dict[str, Any]:
    normalized_slot_id = coerce_text(slot_id)

    def mutate(action: dict[str, Any]) -> dict[str, Any]:
        current = normalize_action_record(action)
        for idx, slot in enumerate(current.get("dispatchSchedule") if isinstance(current.get("dispatchSchedule"), list) else []):
            normalized_slot = normalize_dispatch_slot(slot, action_id=action_id, index=idx)
            if coerce_text(normalized_slot.get("slotId")) != normalized_slot_id:
                continue
            normalized_slot["state"] = "failed"
            normalized_slot["blockedReason"] = coerce_text(blocked_reason)
            normalized_slot["failureClass"] = coerce_text(failure_class)
            normalized_slot["attemptedAt"] = normalized_slot.get("attemptedAt") or now_iso()
            current["dispatchSchedule"][idx] = normalized_slot
            break
        packet = deferred_task_packet_for_action(current)
        if packet:
            packet["lastRealizationAt"] = now_iso()
            packet["lastRealizationStatus"] = coerce_text(failure_class) or "due_task_realization_failed"
            current["deferredTaskPacket"] = normalize_deferred_task_packet(packet)
        aggregate = derive_action_aggregate(
            current,
            [item for item in current.get("dispatchSchedule") if isinstance(item, dict)],
        )
        current["completedDispatchCount"] = int(aggregate.get("completedDispatchCount") or 0)
        current["blockedReason"] = coerce_text(aggregate.get("blockedReason")) or coerce_text(blocked_reason)
        current["state"] = coerce_text(aggregate.get("state")) or "failed"
        current["updatedAt"] = now_iso()
        return current

    updated = _update_action_slot(workspace, action_id, mutate)
    if updated:
        append_event(
            workspace,
            {
                "eventType": "action_due_task_realization_failed",
                "actionId": action_id,
                "actionKind": coerce_text(updated.get("actionKind")),
                "state": coerce_text(updated.get("state")),
                "summary": normalize_preview(
                    f"Outbound action {action_id} due-task realization failed for {normalized_slot_id}: {coerce_text(failure_class) or coerce_text(blocked_reason) or 'due_task_realization_failed'}.",
                    220,
                ),
                "sourceRef": source_ref,
            },
        )
        packet = updated.get("deferredTaskPacket") if isinstance(updated.get("deferredTaskPacket"), dict) else {}
        try:
            import me_anna_spacetime_journal as spacetime_journal

            spacetime_journal.append_spacetime_event(
                workspace,
                {
                    "stream": "deferred_task",
                    "event_type": "deferred_task_failed",
                    "occurred_at": now_iso(),
                    "recorded_at": now_iso(),
                    "lane": "main_lane",
                    "organ_key": "main_lane",
                    "session_key": coerce_text(updated.get("sessionKey")),
                    "turn_id": coerce_text(updated.get("sourceTurnId")),
                    "action_id": action_id,
                    "source_ref": source_ref,
                    "summary": normalize_preview(
                        f"Deferred task packet {coerce_text(packet.get('packetId'))} failed for {action_id}:{normalized_slot_id}.",
                        220,
                    ),
                    "payload_json": {
                        "packet": packet,
                        "slotId": normalized_slot_id,
                        "blockedReason": coerce_text(blocked_reason),
                        "failureClass": coerce_text(failure_class),
                    },
                },
            )
        except Exception:
            pass
    return updated


def build_runtime_state(
    workspace: pathlib.Path,
    *,
    directives_state: dict[str, Any] | None,
    reciprocity_state: dict[str, Any] | None,
    include_synthetic: bool = False,
) -> dict[str, Any]:
    active_permission, directive_id = directives_contact_active(directives_state)
    state = load_state(workspace)
    actions = [normalize_action_record(item) for item in (state.get("actions") if isinstance(state.get("actions"), list) else []) if isinstance(item, dict)]
    visible_state = state_for_actions(actions, include_synthetic=include_synthetic)
    active = [
        item
        for item in actions
        if coerce_text(item.get("state")) in {"pending", "eligible", "queued", "blocked"}
        and visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=include_synthetic)
    ]
    recent_long_silence = next(
        (
            item
            for item in actions
            if coerce_text(item.get("actionKind")) == "long_silence_checkin"
            and visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=include_synthetic)
        ),
        {},
    )
    active_action = active[0] if active else {}
    active_timed = [item for item in active if coerce_text(item.get("actionKind")) == "timed_commitment"]
    lane_counts = {
        lane: len([item for item in active_timed if coerce_text(item.get("laneClass")) == lane])
        for lane in OUTBOUND_LANE_CLASSES
    }
    now_dt = datetime.now(timezone.utc)
    pending_timed_preparations: list[dict[str, Any]] = []
    stale_timed_preparations = [
        item
        for item in pending_timed_preparations
        if not action_review_grace_active(item, current_time=now_dt)
    ]
    latest_proof = {}
    proof_paths = []
    if active_action:
        for slot in (active_action.get("dispatchSchedule") if isinstance(active_action.get("dispatchSchedule"), list) else []):
            if not isinstance(slot, dict):
                continue
            slot_state = coerce_text(slot.get("state"))
            if slot_state not in {"queued", "sent"}:
                continue
            proof_paths.append(coerce_text(slot.get("proofPath")))
    for proof_rel in proof_paths:
        if not proof_rel:
            continue
        latest_proof = read_json(workspace / pathlib.Path(proof_rel), {})
        if isinstance(latest_proof, dict) and latest_proof:
            break
    blocked_reason = coerce_text(active_action.get("blockedReason"))
    reciprocity = dict(reciprocity_state) if isinstance(reciprocity_state, dict) else {}
    if coerce_text(active_action.get("actionKind")) == "long_silence_checkin":
        reciprocity["queuedCheckinCandidate"] = {
            "questionKey": "operator-long-silence-checkin",
            "initiativeClass": "checkin",
            "reasonClass": "long_silence",
            "title": title_for_action("long_silence_checkin"),
            "summary": coerce_text(active_action.get("summary")),
            "replyRequired": False,
            "followupLevel": 0,
            "openedAt": coerce_text(active_action.get("createdAt")),
            "nextEligibleAt": coerce_text(active_action.get("notBefore")),
            "riskClass": "low_risk",
            "shouldPause": False,
            "deliveryState": coerce_text(active_action.get("state")),
            "deliveryQueueId": coerce_text(active_action.get("deliveryQueueId")),
            "operatorMessageId": coerce_text(active_action.get("lastOperatorMessageId")),
            "reviewRequirementClass": "none",
            "reviewAuthorityState": "authoritative" if coerce_text(active_action.get("state")) in {"queued", "sent"} else "",
            "requiredReasoningEffort": "",
        }
        reciprocity["summary"] = (
            "Operator silence is prolonged; a bounded check-in is queued."
            if coerce_text(active_action.get("state")) in {"eligible", "queued"}
            else "Operator silence is prolonged; a bounded check-in is blocked."
            if blocked_reason
            else coerce_text(reciprocity.get("summary"))
        )
    elif recent_long_silence:
        reciprocity["queuedCheckinCandidate"] = {}
        long_silence_state = coerce_text(recent_long_silence.get("state"))
        if long_silence_state == "sent":
            reciprocity["summary"] = "The most recent long-silence check-in was sent."
        elif long_silence_state == "expired":
            reciprocity["summary"] = "The most recent long-silence check-in expired before delivery."
        elif long_silence_state == "failed":
            reciprocity["summary"] = "The most recent long-silence check-in failed and now requires repair."
    timed_lane_summary = (
        normalize_preview(
            f"Timed outbound live-turn actions active={lane_counts.get('live_turn', 0)}.",
            220,
        )
        if active_timed
        else "No active timed outbound actions are present."
    )
    timed_preparation_summary = (
        normalize_preview(
            f"Retired thematic timed outbound preparation pending={len(pending_timed_preparations)}, stale={len(stale_timed_preparations)}.",
            220,
        )
        if pending_timed_preparations or stale_timed_preparations
        else "No retired thematic timed outbound preparation is currently pending."
    )
    return {
        "outboundActionState": visible_state,
        "outboundActionSummary": coerce_text(visible_state.get("summary")),
        "activeOutboundAction": active_action,
        "queuedOutboundActionCount": len(active),
        "latestOutboundProof": latest_proof if isinstance(latest_proof, dict) else {},
        "outboundBlockedReason": blocked_reason,
        "timedOutboundLaneSummary": timed_lane_summary,
        "timedOutboundPreparationSummary": timed_preparation_summary,
        "pendingTimedPreparationCount": len(pending_timed_preparations),
        "staleTimedPreparationCount": len(stale_timed_preparations),
        "contactPermissionActive": active_permission,
        "contactPermissionDirectiveId": directive_id,
        "operatorReciprocityProjection": reciprocity,
    }


def build_action_truth_snapshot(workspace: pathlib.Path, action_id: str) -> dict[str, Any]:
    target_id = normalize_action_ref(action_id)
    if not target_id:
        return {"action": {}, "latestProof": {}, "blockedReason": ""}
    state = load_state(workspace)
    actions = [normalize_action_record(item) for item in (state.get("actions") if isinstance(state.get("actions"), list) else []) if isinstance(item, dict)]
    target = next((item for item in actions if normalize_action_ref(item.get("actionId")) == target_id), {})
    if not isinstance(target, dict) or not target:
        return {"action": {}, "latestProof": {}, "blockedReason": ""}
    latest_proof = {}
    proof_paths: list[str] = []
    for slot in (target.get("dispatchSchedule") if isinstance(target.get("dispatchSchedule"), list) else []):
        if not isinstance(slot, dict):
            continue
        slot_state = coerce_text(slot.get("state"))
        if slot_state not in {"queued", "sent"}:
            continue
        proof_paths.append(coerce_text(slot.get("proofPath")))
    if coerce_text(target.get("proofPath")):
        proof_paths.append(coerce_text(target.get("proofPath")))
    for proof_rel in proof_paths:
        if not proof_rel:
            continue
        latest_proof = read_json(workspace / pathlib.Path(proof_rel), {})
        if isinstance(latest_proof, dict) and latest_proof:
            break
    return {
        "action": target,
        "latestProof": latest_proof if isinstance(latest_proof, dict) else {},
        "blockedReason": coerce_text(target.get("blockedReason")),
    }
