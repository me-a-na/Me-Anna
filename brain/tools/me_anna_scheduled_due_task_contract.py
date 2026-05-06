#!/usr/bin/env python3
"""Structured contract for scheduled due-task execution."""

from __future__ import annotations

import hashlib
import re
from typing import Any


SCHEDULED_DUE_TASK_CONTRACT_KIND = "me_anna_scheduled_due_task_contract_v1"
PROTOCOL_MARKER = "Due-time execution context:"
ANSWER_SUBJECT_MARKER = "Answer subject:"
CONTENT_MODE_MAIN_CTL_LIVE_TURN = "main_ctl_live_turn"
VALID_CONTENT_MODES = {CONTENT_MODE_MAIN_CTL_LIVE_TURN}
DEFERRED_LIVE_TURN_DUE_TASK_CLASS = "deferred_live_turn_due_task"
MAIN_CTL_DEFERRED_TURN_EXECUTOR_KEY = "main_ctl_deferred_turn"
DEFAULT_EXTERNAL_REFERENCE_POLICY = "open_external_reference_surface_when_needed"


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_task_text(value: Any, max_chars: int = 6000) -> str:
    text = coerce_text(value)
    if len(text) <= max_chars:
        return text
    return text[:max_chars]


def normalize_preview(value: Any, max_chars: int = 280) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def strip_due_protocol_envelope_text(value: Any) -> str:
    text = coerce_text(value)
    if PROTOCOL_MARKER not in text:
        return text
    if ANSWER_SUBJECT_MARKER in text:
        return text.split(ANSWER_SUBJECT_MARKER, 1)[1].strip()
    return ""


def text_hash(value: str) -> str:
    return hashlib.sha1(str(value or "").encode("utf-8", errors="replace")).hexdigest()


def quoted_literal_message_text(value: Any) -> str:
    text = coerce_text(value)
    if not text:
        return ""
    matches = re.findall(r'"([^"\r\n]{1,240})"', text)
    if len(matches) != 1:
        return ""
    literal = " ".join(matches[0].split())
    return literal[:240]


def due_time_protocol_instruction() -> str:
    return (
        "The time anchor for this stored operator request is already satisfied. "
        "Do not schedule, store, or acknowledge another reminder. "
        "Respond now to the non-timing content of the original operator request using current controller truth."
    )


def live_turn_task_prompt_from_contract(contract: dict[str, Any] | None) -> str:
    item = normalize_scheduled_due_task_contract(contract or {})
    answer_subject = (
        coerce_text(item.get("answerSubjectText"))
        or coerce_text(item.get("taskPromptText"))
        or coerce_text(item.get("originalPromptText"))
    )
    original_prompt = coerce_text(item.get("originalPromptText"))
    if not answer_subject:
        return ""
    parts = [
        "Due-time execution context:",
        due_time_protocol_instruction(),
        "",
        "Answer subject:",
        answer_subject,
    ]
    return normalize_task_text("\n".join(parts), 6000)


def build_scheduled_due_task_contract(
    *,
    content_mode: str = CONTENT_MODE_MAIN_CTL_LIVE_TURN,
    original_prompt_text: str = "",
    task_prompt_text: str = "",
    answer_subject_text: str = "",
    literal_message_text: str = "",
    source_turn_id: str = "",
    source_directive_id: str = "",
    source_surface: str = "",
    source_message_id: str = "",
    session_key: str = "",
    timezone_basis: str = "",
    external_reference_policy: str = DEFAULT_EXTERNAL_REFERENCE_POLICY,
    allow_external_reference: bool = False,
    authority_boundary: str = "Current chat/channel only; no broader authority is implied.",
    timing_anchor_text: str = "",
) -> dict[str, Any]:
    raw_mode = coerce_text(content_mode)
    mode = raw_mode if raw_mode in VALID_CONTENT_MODES else CONTENT_MODE_MAIN_CTL_LIVE_TURN
    original_prompt = normalize_task_text(strip_due_protocol_envelope_text(original_prompt_text), 6000)
    literal_text = normalize_preview(literal_message_text, 240)
    task_text = normalize_task_text(strip_due_protocol_envelope_text(task_prompt_text), 6000)
    answer_subject = normalize_task_text(strip_due_protocol_envelope_text(answer_subject_text), 6000)
    answer_subject = answer_subject or task_text or original_prompt or literal_text
    task_text = task_text or answer_subject or original_prompt or literal_text
    literal_text = ""
    seed = "|".join(
        [
            mode,
            original_prompt,
            task_text,
            answer_subject,
            literal_text,
            coerce_text(source_turn_id),
            coerce_text(source_directive_id),
        ]
    )
    return normalize_scheduled_due_task_contract(
        {
            "kind": SCHEDULED_DUE_TASK_CONTRACT_KIND,
            "contractId": f"sdtc-{text_hash(seed)[:12]}" if seed.strip("|") else "",
            "contentMode": mode,
            "originalPromptText": original_prompt,
            "taskPromptText": task_text,
            "answerSubjectText": answer_subject,
            "literalMessageText": literal_text,
            "dueProtocolInstruction": due_time_protocol_instruction(),
            "externalReferencePolicy": coerce_text(external_reference_policy) or DEFAULT_EXTERNAL_REFERENCE_POLICY,
            "allowExternalReference": bool(allow_external_reference),
            "authorityBoundary": coerce_text(authority_boundary) or "Current chat/channel only; no broader authority is implied.",
            "timingAnchorText": normalize_preview(timing_anchor_text, 280),
            "sourceTurnId": coerce_text(source_turn_id),
            "sourceDirectiveId": coerce_text(source_directive_id),
            "sourceSurface": coerce_text(source_surface),
            "sourceMessageId": coerce_text(source_message_id),
            "sessionKey": coerce_text(session_key),
            "timezoneBasis": coerce_text(timezone_basis),
        }
    )


def normalize_scheduled_due_task_contract(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    mode = coerce_text(payload.get("contentMode") or payload.get("dueTaskContentMode") or payload.get("executionContentMode"))
    if mode not in VALID_CONTENT_MODES:
        mode = CONTENT_MODE_MAIN_CTL_LIVE_TURN
    original_prompt = normalize_task_text(strip_due_protocol_envelope_text(payload.get("originalPromptText")), 6000)
    task_text = normalize_task_text(strip_due_protocol_envelope_text(payload.get("taskPromptText")), 6000)
    answer_subject = normalize_task_text(strip_due_protocol_envelope_text(payload.get("answerSubjectText") or payload.get("nonTimingTaskText")), 6000)
    literal_text = normalize_preview(payload.get("literalMessageText") or payload.get("messageText"), 240)
    answer_subject = answer_subject or task_text or original_prompt or literal_text
    task_text = task_text or answer_subject or original_prompt or literal_text
    literal_text = ""
    valid = bool(task_text or answer_subject or original_prompt)
    contract_id = coerce_text(payload.get("contractId"))
    if not contract_id:
        seed = "|".join(
            [
                mode,
                original_prompt,
                task_text,
                answer_subject,
                literal_text,
                coerce_text(payload.get("sourceTurnId")),
                coerce_text(payload.get("sourceDirectiveId")),
            ]
        )
        contract_id = f"sdtc-{text_hash(seed)[:12]}" if seed.strip("|") else ""
    return {
        "kind": SCHEDULED_DUE_TASK_CONTRACT_KIND,
        "contractId": contract_id,
        "contentMode": mode,
        "taskClass": DEFERRED_LIVE_TURN_DUE_TASK_CLASS,
        "executorKey": MAIN_CTL_DEFERRED_TURN_EXECUTOR_KEY,
        "originalPromptText": original_prompt,
        "taskPromptText": task_text,
        "answerSubjectText": answer_subject,
        "literalMessageText": literal_text,
        "dueProtocolInstruction": coerce_text(payload.get("dueProtocolInstruction")) or due_time_protocol_instruction(),
        "externalReferencePolicy": coerce_text(payload.get("externalReferencePolicy")) or DEFAULT_EXTERNAL_REFERENCE_POLICY,
        "allowExternalReference": bool(payload.get("allowExternalReference")),
        "authorityBoundary": coerce_text(payload.get("authorityBoundary")) or "Current chat/channel only; no broader authority is implied.",
        "timingAnchorText": normalize_preview(payload.get("timingAnchorText"), 280),
        "sourceTurnId": coerce_text(payload.get("sourceTurnId")),
        "sourceDirectiveId": coerce_text(payload.get("sourceDirectiveId")),
        "sourceSurface": coerce_text(payload.get("sourceSurface")),
        "sourceMessageId": coerce_text(payload.get("sourceMessageId")),
        "sessionKey": coerce_text(payload.get("sessionKey")),
        "timezoneBasis": coerce_text(payload.get("timezoneBasis")),
        "valid": valid,
        "invalidReason": "" if valid else "missing_literal_or_live_task_text",
    }


def contract_executor_policy(value: Any) -> dict[str, Any]:
    contract = normalize_scheduled_due_task_contract(value)
    return {
        "valid": bool(contract.get("valid")),
        "contentMode": coerce_text(contract.get("contentMode")),
        "taskClass": coerce_text(contract.get("taskClass")),
        "executorKey": coerce_text(contract.get("executorKey")),
        "invalidReason": coerce_text(contract.get("invalidReason")),
    }
