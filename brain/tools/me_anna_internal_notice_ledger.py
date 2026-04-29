#!/usr/bin/env python3
"""Internal notice quarantine for ME-ANNA operator-visible delivery."""

from __future__ import annotations

import json
import pathlib
import uuid
from datetime import datetime, timezone
from typing import Any


INTERNAL_NOTICE_LEDGER_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "internal-notice-ledger.jsonl"
INTERNAL_NOTICE_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "internal-notice-state.json"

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


def normalize_preview(value: Any, max_chars: int = 320) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True, sort_keys=True) + "\n")


def classify_notice_kind(text: Any, *, source_mode: Any = "", title: Any = "", context: dict[str, Any] | None = None) -> str:
    normalized = " ".join([coerce_text(title), coerce_text(text), coerce_text(source_mode)]).strip()
    lowered = normalized.lower()
    ctx = context if isinstance(context, dict) else {}
    if any(marker in normalized for marker in MACHINERY_DIAGNOSTICS):
        return "fail_closed_diagnostic"
    if "promote this" in lowered or "review candidate" in lowered or "review-candidate" in lowered:
        return "review_candidate"
    if "11d" in lowered or coerce_text(ctx.get("awarenessSourceClass")) == "11d":
        return "learning_notice"
    if coerce_text(source_mode) in {"implementation_awareness_review", "critical_repair"}:
        return "review_candidate"
    if coerce_text(source_mode) in {"debug", "audit"}:
        return "debug"
    return "notice"


def normalize_notice(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    text = coerce_text(payload.get("text") or payload.get("message") or payload.get("summary"))
    kind = coerce_text(payload.get("noticeKind")) or classify_notice_kind(
        text,
        source_mode=payload.get("sourceMode"),
        title=payload.get("title"),
        context=payload.get("context") if isinstance(payload.get("context"), dict) else {},
    )
    return {
        "noticeId": coerce_text(payload.get("noticeId")) or f"in-{uuid.uuid4().hex[:16]}",
        "turnId": coerce_text(payload.get("turnId")),
        "sessionKey": coerce_text(payload.get("sessionKey")),
        "sourceOrgan": coerce_text(payload.get("sourceOrgan")) or "unknown",
        "sourceMode": coerce_text(payload.get("sourceMode")),
        "noticeKind": kind,
        "text": text,
        "textPreview": normalize_preview(text, 500),
        "visibility": "internal_only",
        "mayDeliverToOperator": bool(payload.get("mayDeliverToOperator")) and coerce_text(payload.get("visibility")) == "operator_visible",
        "createdAt": coerce_text(payload.get("createdAt")) or now_iso(),
        "sourceRef": coerce_text(payload.get("sourceRef")),
    }


def default_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_internal_notice_state_v1",
        "available": True,
        "latestNotice": {},
        "blockedDeliveryCount": 0,
        "summary": "No internal notices recorded yet.",
        "ledgerPath": str(INTERNAL_NOTICE_LEDGER_REL),
        "statePath": str(INTERNAL_NOTICE_STATE_REL),
        "lastUpdatedAt": "",
    }


def load_state(workspace: pathlib.Path) -> dict[str, Any]:
    state = default_state()
    payload = read_json(workspace / INTERNAL_NOTICE_STATE_REL, {})
    if isinstance(payload, dict):
        state.update(payload)
    state["ledgerPath"] = str(INTERNAL_NOTICE_LEDGER_REL)
    state["statePath"] = str(INTERNAL_NOTICE_STATE_REL)
    return state


def record_internal_notice(workspace: pathlib.Path, payload: dict[str, Any] | None = None, **kwargs: Any) -> dict[str, Any]:
    merged = payload if isinstance(payload, dict) else {}
    if kwargs:
        merged = {**merged, **kwargs}
    notice = normalize_notice(merged)
    append_jsonl(workspace / INTERNAL_NOTICE_LEDGER_REL, notice)
    state = load_state(workspace)
    state["latestNotice"] = notice
    state["summary"] = normalize_preview(f"{notice['noticeKind']}: {notice['textPreview']}", 240)
    state["lastUpdatedAt"] = coerce_text(notice.get("createdAt")) or now_iso()
    write_json(workspace / INTERNAL_NOTICE_STATE_REL, state)
    return notice


def delivery_block_reason(
    *,
    visibility_class: Any,
    origin_class: Any = "",
    source_mode: Any = "",
    title: Any = "",
    message: Any = "",
    context: dict[str, Any] | None = None,
) -> str:
    visibility = coerce_text(visibility_class)
    origin = coerce_text(origin_class)
    text = coerce_text(message)
    if visibility in {"internal_only", "hidden_synthetic"}:
        return f"visibility_{visibility}_not_operator_deliverable"
    if origin in {"system", "internal", "debug"} and visibility != "operator_visible":
        return "internal_origin_without_operator_visibility"
    kind = classify_notice_kind(text, source_mode=source_mode, title=title, context=context)
    if kind in {"fail_closed_diagnostic", "review_candidate", "learning_notice", "debug"}:
        return f"internal_notice_kind_{kind}_not_operator_deliverable"
    return ""


def record_blocked_delivery(
    workspace: pathlib.Path,
    *,
    message_id: str,
    reason: str,
    title: str = "",
    message: str = "",
    session_key: str = "",
    source_mode: str = "",
) -> dict[str, Any]:
    notice = record_internal_notice(
        workspace,
        {
            "noticeId": f"blocked-delivery-{coerce_text(message_id) or uuid.uuid4().hex[:12]}",
            "sessionKey": session_key,
            "sourceOrgan": "delivery_quarantine",
            "sourceMode": source_mode,
            "noticeKind": "delivery_quarantine",
            "text": message or title or reason,
            "sourceRef": message_id,
        },
    )
    state = load_state(workspace)
    state["blockedDeliveryCount"] = int(state.get("blockedDeliveryCount") or 0) + 1
    state["latestNotice"] = notice
    state["summary"] = normalize_preview(f"Blocked operator delivery {message_id}: {reason}", 240)
    state["lastUpdatedAt"] = now_iso()
    write_json(workspace / INTERNAL_NOTICE_STATE_REL, state)
    return notice


def validate_no_visible_machinery_text(text: Any) -> list[str]:
    normalized = coerce_text(text)
    issues: list[str] = []
    for marker in MACHINERY_DIAGNOSTICS:
        if marker in normalized:
            issues.append(f"visible_machinery_diagnostic:{marker}")
    return issues
